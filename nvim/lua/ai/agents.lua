-- ============================================================================
-- AI-Agent-Driven Development Integration
-- Seamless Jcode / Claude sidebar, live buffer auto-reload with LetterFlow,
-- context/diagnostic dispatch, and diff review.
-- ============================================================================

local M = {}

local active_agent = nil
local agent_terminals = {}
local watch_timer = nil
local fs_watchers = {}
local last_self_write = {}
local pending_edits = {}
local edit_queue = {}
local queue_processing = false
M.auto_follow = true

local ignored_dirs = {
    [".git"] = true,
    ["node_modules"] = true,
    ["target"] = true,
    ["dist"] = true,
    ["build"] = true,
    [".cache"] = true,
    ["tempdir"] = true,
    ["__pycache__"] = true,
    [".venv"] = true,
}

local function is_ignored_file(name)
    if not name or name == "" then
        return true
    end
    if name:sub(1, 1) == "." and not name:match("^%.env") then
        return true
    end
    if name:match("%.sw[a-z]$") or name:match("~$") or name:match("%.tmp$") or name:match("%.bak$") then
        return true
    end
    return false
end

local function find_code_win()
    local cur = vim.api.nvim_get_current_win()
    local cur_buf = vim.api.nvim_win_get_buf(cur)
    if vim.bo[cur_buf].buftype == "" and vim.api.nvim_win_get_config(cur).relative == "" then
        return cur
    end
    for _, win in ipairs(vim.api.nvim_list_wins()) do
        if vim.api.nvim_win_get_config(win).relative == "" then
            local b = vim.api.nvim_win_get_buf(win)
            if vim.bo[b].buftype == "" then
                return win
            end
        end
    end
    return nil
end

local function popup_and_animate(filepath)
    if not M.auto_follow then
        return false
    end
    local stat = vim.uv.fs_stat(filepath)
    if not stat or stat.type ~= "file" or stat.size > 512 * 1024 then
        return false
    end

    local now = vim.uv.hrtime()
    if last_self_write[filepath] and (now - last_self_write[filepath]) < 1.5e9 then
        return false
    end

    local prev_win = vim.api.nvim_get_current_win()
    local prev_mode = vim.fn.mode()
    local code_win = find_code_win()
    if not code_win then
        return false
    end

    local existing_buf = vim.fn.bufnr(filepath)
    local was_loaded = (existing_buf ~= -1 and vim.api.nvim_buf_is_loaded(existing_buf))
    local bufnr
    local did_animate = false

    vim.api.nvim_win_call(code_win, function()
        if was_loaded then
            bufnr = existing_buf
            if vim.api.nvim_win_get_buf(code_win) ~= bufnr then
                vim.api.nvim_win_set_buf(code_win, bufnr)
            end
            pcall(vim.cmd, "silent! checktime " .. bufnr)
        else
            pcall(vim.cmd, "silent! edit " .. vim.fn.fnameescape(filepath))
            bufnr = vim.api.nvim_win_get_buf(code_win)
        end

        if bufnr and vim.api.nvim_buf_is_valid(bufnr) then
            local ok_lf, lf = pcall(require, "ai.letterflow")
            if ok_lf then
                local count, first_line
                if was_loaded then
                    count, first_line = lf.animate_diff(bufnr)
                    -- If FileChangedShellPost already started animating, keep it!
                    if (not count or count == 0) and lf.is_animating(bufnr) then
                        did_animate = true
                    end
                else
                    -- Newly opened/created file: animate its visible lines immediately
                    local top = vim.fn.line("w0")
                    local bot = math.min(vim.fn.line("w$"), top + 25)
                    local lines = {}
                    for l = top, bot do
                        table.insert(lines, l)
                    end
                    if #lines > 0 then
                        lf.animate_lines(bufnr, lines)
                        count, first_line = #lines, top
                    end
                end

                if first_line and first_line >= 1 then
                    local max_l = vim.api.nvim_buf_line_count(bufnr)
                    pcall(vim.api.nvim_win_set_cursor, code_win, { math.min(first_line, max_l), 0 })
                    pcall(vim.cmd, "normal! zz")
                end
                if count and count > 0 then
                    did_animate = true
                    local short = vim.fn.fnamemodify(filepath, ":.")
                    vim.notify(
                        string.format("AI updated %s (+%d line%s)", short, count, count == 1 and "" or "s"),
                        vim.log.levels.INFO,
                        { title = "AI Live Follow" }
                    )
                end
            end
        end
    end)

    -- Keep user's cursor in the AI terminal if they were typing there
    if vim.api.nvim_win_is_valid(prev_win) and prev_win ~= code_win then
        vim.api.nvim_set_current_win(prev_win)
        if prev_mode == "t" then
            vim.cmd("startinsert")
        end
    end

    return did_animate
end

local function process_edit_queue()
    if #edit_queue == 0 then
        queue_processing = false
        return
    end
    queue_processing = true
    local next_file = table.remove(edit_queue, 1)
    local animated = popup_and_animate(next_file)
    local delay = animated and 800 or 50
    vim.defer_fn(process_edit_queue, delay)
end

local function enqueue_edit(filepath)
    for _, existing in ipairs(edit_queue) do
        if existing == filepath then
            return
        end
    end
    if #edit_queue >= 8 then
        table.remove(edit_queue, 1)
    end
    table.insert(edit_queue, filepath)
    if not queue_processing then
        process_edit_queue()
    end
end

local function watch_dir(dir, depth)
    if depth > 4 or fs_watchers[dir] then
        return
    end
    local handle = vim.uv.new_fs_event()
    if not handle then
        return
    end
    local ok = pcall(function()
        handle:start(dir, {}, vim.schedule_wrap(function(err, filename)
            if err or not filename or is_ignored_file(filename) then
                return
            end
            local full = dir .. "/" .. filename
            if pending_edits[full] then
                pending_edits[full]:stop()
                pending_edits[full]:close()
            end
            local t = vim.uv.new_timer()
            pending_edits[full] = t
            t:start(120, 0, vim.schedule_wrap(function()
                if pending_edits[full] == t then
                    pending_edits[full] = nil
                end
                if not t:is_closing() then
                    t:stop()
                    t:close()
                end
                local st = vim.uv.fs_stat(full)
                if st and st.type == "directory" and not ignored_dirs[filename] then
                    watch_dir(full, depth + 1)
                else
                    enqueue_edit(full)
                end
            end))
        end))
    end)
    if ok then
        fs_watchers[dir] = handle
    else
        handle:close()
    end

    local scan = vim.uv.fs_scandir(dir)
    if not scan then
        return
    end
    while true do
        local name, typ = vim.uv.fs_scandir_next(scan)
        if not name then
            break
        end
        if typ == "directory" and not ignored_dirs[name] and name:sub(1, 1) ~= "." then
            watch_dir(dir .. "/" .. name, depth + 1)
        end
    end
end

local function stop_workspace_watchers()
    for dir, h in pairs(fs_watchers) do
        if not h:is_closing() then
            h:stop()
            h:close()
        end
        fs_watchers[dir] = nil
    end
end

function M.toggle_follow()
    M.auto_follow = not M.auto_follow
    vim.notify(
        "AI auto-popup follow " .. (M.auto_follow and "enabled" or "disabled"),
        vim.log.levels.INFO,
        { title = "AI Live Follow" }
    )
end

M.agents = {
    jcode = { cmd = "jcode", label = "Jcode", icon = "" },
    claude = { cmd = "claude", label = "Claude", icon = "" },
}

local function default_agent()
    if vim.fn.executable("jcode") == 1 then
        return "jcode"
    elseif vim.fn.executable("claude") == 1 then
        return "claude"
    end
    return "jcode"
end

local function is_term_alive(term)
    return term and term.buf and vim.api.nvim_buf_is_valid(term.buf)
end

local function start_watcher()
    if watch_timer then
        return
    end
    watch_timer = vim.uv.new_timer()
    watch_timer:start(1000, 1000, vim.schedule_wrap(function()
        if vim.fn.getcmdwintype() == "" and vim.fn.mode() ~= "c" then
            pcall(vim.cmd, "silent! checktime")
        end
    end))
end

local function stop_watcher_if_idle()
    for _, term in pairs(agent_terminals) do
        if is_term_alive(term) then
            return
        end
    end
    if watch_timer then
        if not watch_timer:is_closing() then
            watch_timer:stop()
            watch_timer:close()
        end
        watch_timer = nil
    end
end

function M.toggle(name)
    name = name or active_agent or default_agent()
    local spec = M.agents[name]
    if not spec then
        vim.notify("Unknown AI agent: " .. tostring(name), vim.log.levels.ERROR, { title = "AI Agents" })
        return
    end
    if vim.fn.executable(spec.cmd) ~= 1 then
        vim.notify(spec.label .. " CLI not found in PATH", vim.log.levels.WARN, { title = "AI Agents" })
        return
    end

    local ok, snacks = pcall(require, "snacks")
    if not ok or not snacks.terminal then
        vim.notify("snacks.nvim terminal is required for AI sidebar", vim.log.levels.ERROR, { title = "AI Agents" })
        return
    end

    active_agent = name
    local term = snacks.terminal.toggle(spec.cmd, {
        win = {
            position = "right",
            width = 0.42,
            wo = {
                winbar = " " .. spec.icon .. " " .. spec.label .. " Agent ",
            },
        },
        interactive = true,
    })
    agent_terminals[name] = term
    start_watcher()
    return term
end

local function send_to_agent(text)
    local name = active_agent or default_agent()
    local term = agent_terminals[name]
    if not is_term_alive(term) then
        term = M.toggle(name)
    end
    if not is_term_alive(term) then
        return
    end

    local job_id = vim.bo[term.buf].channel
    if job_id and job_id > 0 then
        vim.api.nvim_chan_send(job_id, text .. "\n")
        vim.notify("Sent to " .. M.agents[name].label, vim.log.levels.INFO, { title = "AI Agents" })
    end
end

function M.send_context(is_visual)
    local file = vim.fn.expand("%:.")
    if file == "" then
        vim.notify("Current buffer has no file path", vim.log.levels.WARN, { title = "AI Agents" })
        return
    end

    local line_start, line_end
    if is_visual then
        line_start = vim.fn.line("'<")
        line_end = vim.fn.line("'>")
    else
        line_start = vim.fn.line(".")
        line_end = line_start
    end

    local ref = string.format("@%s:%d-%d", file, line_start, line_end)
    send_to_agent(ref)
end

function M.fix_diagnostics()
    local bufnr = vim.api.nvim_get_current_buf()
    local file = vim.fn.expand("%:.")
    local diags = vim.diagnostic.get(bufnr)
    if #diags == 0 then
        vim.notify("No LSP diagnostics in current buffer", vim.log.levels.INFO, { title = "AI Agents" })
        return
    end

    local lines = { "Fix the following diagnostics in @" .. file .. ":" }
    for i, d in ipairs(diags) do
        if i > 10 then
            table.insert(lines, string.format("... and %d more", #diags - 10))
            break
        end
        table.insert(lines, string.format("- L%d: %s", (d.lnum or 0) + 1, (d.message or ""):gsub("\n", " ")))
    end
    send_to_agent(table.concat(lines, "\n"))
end

function M.quick_prompt()
    local ok, snacks = pcall(require, "snacks")
    local file = vim.fn.expand("%:.")
    local prompt_title = "Ask " .. M.agents[active_agent or default_agent()].label .. (file ~= "" and (" (" .. file .. ")") or "")

    local on_confirm = function(input)
        if not input or vim.trim(input) == "" then
            return
        end
        local msg = file ~= "" and (string.format("@%s %s", file, input)) or input
        send_to_agent(msg)
    end

    if ok and snacks.input then
        snacks.input({ prompt = prompt_title }, on_confirm)
    else
        vim.ui.input({ prompt = prompt_title .. ": " }, on_confirm)
    end
end

function M.status()
    local ok, lf = pcall(require, "ai.letterflow")
    if ok and lf.is_animating() then
        return "✦ Flowing"
    end
    if active_agent and is_term_alive(agent_terminals[active_agent]) then
        local spec = M.agents[active_agent]
        return spec.icon .. " " .. spec.label
    end
    return ""
end

function M.setup()
    vim.o.autoread = true
    start_watcher()
    watch_dir(vim.fn.getcwd(), 0)

    local group = vim.api.nvim_create_augroup("AIAgentsWatch", { clear = true })
    vim.api.nvim_create_autocmd("BufWritePost", {
        group = group,
        callback = function(args)
            local path = vim.api.nvim_buf_get_name(args.buf)
            if path ~= "" then
                last_self_write[path] = vim.uv.hrtime()
            end
        end,
    })

    vim.api.nvim_create_autocmd("DirChanged", {
        group = group,
        callback = function()
            stop_workspace_watchers()
            watch_dir(vim.fn.getcwd(), 0)
        end,
    })

    vim.api.nvim_create_autocmd({ "FocusGained", "BufEnter", "CursorHold", "CursorHoldI" }, {
        group = group,
        callback = function()
            if vim.fn.getcmdwintype() == "" then
                pcall(vim.cmd, "silent! checktime")
            end
        end,
    })

    vim.api.nvim_create_autocmd("TermClose", {
        group = group,
        callback = function()
            vim.schedule(stop_watcher_if_idle)
        end,
    })

    -- Keybindings under <leader>a
    local map = vim.keymap.set
    map("n", "<leader>aa", function() M.toggle("jcode") end, { desc = "Toggle Jcode Agent" })
    map("n", "<leader>ac", function() M.toggle("claude") end, { desc = "Toggle Claude Agent" })
    map("n", "<leader>ap", M.quick_prompt, { desc = "Prompt AI Agent" })
    map("n", "<leader>as", function() M.send_context(false) end, { desc = "Send line context to AI" })
    map("v", "<leader>as", function() M.send_context(true) end, { desc = "Send selection to AI" })
    map("n", "<leader>ad", M.fix_diagnostics, { desc = "Fix buffer diagnostics with AI" })
    map("n", "<leader>aD", "<cmd>DiffviewOpen<cr>", { desc = "Review AI changes (Diffview)" })
    map("n", "<leader>af", "<cmd>LetterFlowDemo<cr>", { desc = "Preview LetterFlow animation" })
    map("n", "<leader>at", "<cmd>LetterFlowToggle<cr>", { desc = "Toggle LetterFlow animation" })
    map("n", "<leader>aw", M.toggle_follow, { desc = "Toggle AI auto-popup follow" })
    vim.api.nvim_create_user_command("AIFollowToggle", M.toggle_follow, { desc = "Toggle AI auto-popup follow" })
end

return M
