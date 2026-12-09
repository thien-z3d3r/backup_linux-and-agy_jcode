-- ============================================================================
-- Letter-Flow 4-Corner Particle Animation Engine (60fps, time-based)
-- Renders text changes by flying letters from all 4 corners of the editor
-- window along smooth ease-out quartic curves into their exact line positions.
-- Uses batched non-destructive extmarks (undo history & buffer stay 100% clean).
-- ============================================================================

local M = {}

local ns = vim.api.nvim_create_namespace("ai_letterflow")
local snapshots = {}
local active_timers = {}

M.config = {
    enabled = true,
    fps = 60,
    duration_ms = 650,
    max_stagger_ms = 220,
    max_animated_lines = 40,
    max_particles = 240,
    animate_normal_edits = true,
}

local function setup_highlights()
    vim.api.nvim_set_hl(0, "LetterFlowHead", { fg = "#ffffff", bg = "#3b4261", bold = true })
    vim.api.nvim_set_hl(0, "LetterFlowFly1", { fg = "#61afef", bold = true })
    vim.api.nvim_set_hl(0, "LetterFlowFly2", { fg = "#c678dd", bold = true })
    vim.api.nvim_set_hl(0, "LetterFlowFly3", { fg = "#98c379", bold = true })
    vim.api.nvim_set_hl(0, "LetterFlowFly4", { fg = "#e5c07b", bold = true })
    vim.api.nvim_set_hl(0, "LetterFlowTrail", { fg = "#4b5263" })
    vim.api.nvim_set_hl(0, "LetterFlowMask", { fg = "#1e222a", bg = "#1e222a" })
    vim.api.nvim_set_hl(0, "LetterFlowLineBg", { bg = "#262c3a" })
end

local corner_hls = {
    "LetterFlowFly1", -- Top-Left (blue)
    "LetterFlowFly2", -- Top-Right (purple)
    "LetterFlowFly3", -- Bottom-Left (green)
    "LetterFlowFly4", -- Bottom-Right (gold)
}

function M.is_animating(bufnr)
    if bufnr then
        return active_timers[bufnr] ~= nil
    end
    return next(active_timers) ~= nil
end

function M.stop(bufnr)
    local timer = active_timers[bufnr]
    if timer then
        if not timer:is_closing() then
            timer:stop()
            timer:close()
        end
        active_timers[bufnr] = nil
    end
    if vim.api.nvim_buf_is_valid(bufnr) then
        vim.api.nvim_buf_clear_namespace(bufnr, ns, 0, -1)
    end
end

function M.snapshot(bufnr)
    bufnr = bufnr or vim.api.nvim_get_current_buf()
    if not vim.api.nvim_buf_is_valid(bufnr) or vim.bo[bufnr].buftype ~= "" then
        return
    end
    snapshots[bufnr] = vim.api.nvim_buf_get_lines(bufnr, 0, -1, false)
end

local function ease_out_quart(t)
    local inv = 1 - t
    return 1 - (inv * inv * inv * inv)
end

--- Fly letters from all 4 corners of the visible window into `line_numbers` (1-based).
function M.animate_lines(bufnr, line_numbers)
    if not M.config.enabled then
        return
    end
    if not vim.api.nvim_buf_is_valid(bufnr) or #line_numbers == 0 then
        return
    end

    M.stop(bufnr)

    local win = vim.fn.bufwinid(bufnr)
    local buf_line_count = vim.api.nvim_buf_line_count(bufnr)
    local top_row = 0
    local bot_row = math.max(0, buf_line_count - 1)
    local win_width = 80

    if win ~= -1 and vim.api.nvim_win_is_valid(win) then
        top_row = math.max(0, vim.fn.line("w0", win) - 1)
        bot_row = math.min(buf_line_count - 1, vim.fn.line("w$", win) - 1)
        local win_info = vim.fn.getwininfo(win)[1]
        if win_info then
            win_width = math.max(20, (win_info.width or 80) - (win_info.textoff or 0) - 2)
        else
            win_width = math.max(20, vim.api.nvim_win_get_width(win) - 6)
        end
    end

    local corners = {
        { row = top_row, col = 0 },         -- 1: Top-Left
        { row = top_row, col = win_width }, -- 2: Top-Right
        { row = bot_row, col = 0 },         -- 3: Bottom-Left
        { row = bot_row, col = win_width }, -- 4: Bottom-Right
    }

    local particles = {}
    local masked_lines = {}
    local animated_line_count = 0

    for _, lnum in ipairs(line_numbers) do
        local row0 = lnum - 1
        if row0 >= top_row and row0 <= bot_row and animated_line_count < M.config.max_animated_lines then
            local text = vim.api.nvim_buf_get_lines(bufnr, row0, row0 + 1, false)[1] or ""
            local char_count = vim.fn.strchars(text)
            if char_count > 0 then
                animated_line_count = animated_line_count + 1
                local line_chars = {}
                local col_w = 0

                for i = 0, char_count - 1 do
                    local ch = vim.fn.strcharpart(text, i, 1)
                    local w = math.max(1, vim.fn.strdisplaywidth(ch))
                    local entry = { ch = ch, col = col_w, w = w, landed = (ch == " " or ch == "\t") }
                    line_chars[i + 1] = entry

                    if not entry.landed and #particles < M.config.max_particles then
                        local cidx = ((#particles + row0) % 4) + 1
                        local corner = corners[cidx]
                        local arc = ((cidx == 1 or cidx == 4) and 1 or -1) * (1.2 + ((#particles % 4) * 0.5))
                        local stagger_ratio = ((#particles * 37) % 100) / 100
                        table.insert(particles, {
                            ch = ch,
                            hl = corner_hls[cidx],
                            start_row = corner.row,
                            start_col = corner.col,
                            target_row = row0,
                            target_col = col_w,
                            arc = arc,
                            delay_ms = stagger_ratio * M.config.max_stagger_ms,
                            line_entry = entry,
                            prev_row = nil,
                            prev_col = nil,
                        })
                    else
                        entry.landed = true
                    end

                    col_w = col_w + w
                end

                masked_lines[row0] = line_chars
            end
        end
    end

    if #particles == 0 then
        return
    end

    local start_ns = vim.uv.hrtime()
    local dur_ms = M.config.duration_ms
    local interval = math.max(12, math.floor(1000 / M.config.fps))
    local timer = vim.uv.new_timer()
    active_timers[bufnr] = timer

    timer:start(0, interval, vim.schedule_wrap(function()
        if not vim.api.nvim_buf_is_valid(bufnr) or active_timers[bufnr] ~= timer then
            M.stop(bufnr)
            return
        end

        local elapsed_ms = (vim.uv.hrtime() - start_ns) / 1e6
        vim.api.nvim_buf_clear_namespace(bufnr, ns, 0, -1)
        local current_lines = vim.api.nvim_buf_line_count(bufnr)
        local max_row = math.min(bot_row, current_lines - 1)
        local all_done = true

        -- 1. Update particles along smooth time-based ease-out quartic curves
        for _, p in ipairs(particles) do
            local local_ms = elapsed_ms - p.delay_ms
            if local_ms < dur_ms then
                all_done = false
                if local_ms >= 0 then
                    local t = ease_out_quart(local_ms / dur_ms)
                    local curve = math.sin(t * math.pi) * p.arc
                    local cur_row = math.floor(p.start_row + (p.target_row - p.start_row) * t + curve + 0.5)
                    local cur_col = math.floor(p.start_col + (p.target_col - p.start_col) * t + 0.5)

                    cur_row = math.max(top_row, math.min(max_row, cur_row))
                    cur_col = math.max(0, cur_col)

                    if p.prev_row and p.prev_col and (p.prev_row ~= cur_row or p.prev_col ~= cur_col) then
                        pcall(vim.api.nvim_buf_set_extmark, bufnr, ns, p.prev_row, 0, {
                            virt_text = { { "·", "LetterFlowTrail" } },
                            virt_text_win_col = p.prev_col,
                            virt_text_pos = "overlay",
                            priority = 240,
                        })
                    end

                    local hl = (local_ms >= dur_ms - 80) and "LetterFlowHead" or p.hl
                    pcall(vim.api.nvim_buf_set_extmark, bufnr, ns, cur_row, 0, {
                        virt_text = { { p.ch, hl } },
                        virt_text_win_col = cur_col,
                        virt_text_pos = "overlay",
                        priority = 250,
                    })

                    p.prev_row = cur_row
                    p.prev_col = cur_col
                end
            else
                p.line_entry.landed = true
            end
        end

        -- 2. Batched masking: 1 extmark per contiguous unlanded span (10x fewer extmarks)
        for row0, chars in pairs(masked_lines) do
            if row0 < current_lines then
                local has_unlanded = false
                local run_start = nil
                local run_width = 0

                for _, entry in ipairs(chars) do
                    if not entry.landed then
                        has_unlanded = true
                        if not run_start then
                            run_start = entry.col
                            run_width = entry.w
                        else
                            run_width = run_width + entry.w
                        end
                    elseif run_start then
                        pcall(vim.api.nvim_buf_set_extmark, bufnr, ns, row0, 0, {
                            virt_text = { { string.rep(" ", run_width), "LetterFlowMask" } },
                            virt_text_win_col = run_start,
                            virt_text_pos = "overlay",
                            priority = 210,
                        })
                        run_start = nil
                        run_width = 0
                    end
                end

                if run_start then
                    pcall(vim.api.nvim_buf_set_extmark, bufnr, ns, row0, 0, {
                        virt_text = { { string.rep(" ", run_width), "LetterFlowMask" } },
                        virt_text_win_col = run_start,
                        virt_text_pos = "overlay",
                        priority = 210,
                    })
                end

                if has_unlanded then
                    pcall(vim.api.nvim_buf_set_extmark, bufnr, ns, row0, 0, {
                        line_hl_group = "LetterFlowLineBg",
                        priority = 100,
                    })
                end
            end
        end

        pcall(vim.cmd, "redraw")
        if all_done then
            M.stop(bufnr)
            pcall(vim.cmd, "redraw")
        end
    end))
end

--- Diff previous snapshot against current buffer and animate changed lines.
--- Returns count of changed lines and the first changed 1-based line number.
function M.animate_diff(bufnr)
    bufnr = bufnr or vim.api.nvim_get_current_buf()
    if not vim.api.nvim_buf_is_valid(bufnr) then
        return 0, nil
    end

    local new_lines = vim.api.nvim_buf_get_lines(bufnr, 0, -1, false)
    local old_lines = snapshots[bufnr]
    snapshots[bufnr] = new_lines

    if not old_lines then
        -- Brand new file opened by AI: animate first 25 visible lines
        local lines = {}
        local limit = math.min(#new_lines, 25)
        for l = 1, limit do
            table.insert(lines, l)
        end
        if #lines > 0 then
            M.animate_lines(bufnr, lines)
        end
        return #lines, 1
    end

    local old_text = table.concat(old_lines, "\n") .. "\n"
    local new_text = table.concat(new_lines, "\n") .. "\n"
    if old_text == new_text then
        return 0, nil
    end

    local hunks = vim.diff(old_text, new_text, { result_type = "indices" })
    local changed = {}
    for _, hunk in ipairs(hunks) do
        local start_b, count_b = hunk[3], hunk[4]
        for lnum = start_b, start_b + count_b - 1 do
            table.insert(changed, lnum)
        end
    end

    if #changed > 0 then
        M.animate_lines(bufnr, changed)
        return #changed, changed[1]
    end
    return 0, nil
end

--- Demo command: fly letters from all 4 corners into visible lines.
function M.demo()
    local bufnr = vim.api.nvim_get_current_buf()
    local top = vim.fn.line("w0")
    local bot = math.min(vim.fn.line("w$"), top + 20)
    local lines = {}
    for l = top, bot do
        table.insert(lines, l)
    end
    M.animate_lines(bufnr, lines)
end

function M.toggle()
    M.config.enabled = not M.config.enabled
    if not M.config.enabled then
        for bufnr, _ in pairs(active_timers) do
            M.stop(bufnr)
        end
    end
    vim.notify(
        "LetterFlow animation " .. (M.config.enabled and "enabled" or "disabled"),
        vim.log.levels.INFO,
        { title = "AI LetterFlow" }
    )
end

function M.setup(opts)
    M.config = vim.tbl_deep_extend("force", M.config, opts or {})
    setup_highlights()

    local group = vim.api.nvim_create_augroup("AILetterFlow", { clear = true })

    vim.api.nvim_create_autocmd("ColorScheme", {
        group = group,
        callback = setup_highlights,
    })

    vim.api.nvim_create_autocmd({ "BufReadPost", "BufWritePost", "InsertLeave" }, {
        group = group,
        callback = function(args)
            M.snapshot(args.buf)
        end,
    })

    vim.api.nvim_create_autocmd("TextChanged", {
        group = group,
        callback = function(args)
            if M.config.animate_normal_edits and vim.bo[args.buf].buftype == "" then
                M.animate_diff(args.buf)
            end
        end,
    })

    vim.api.nvim_create_autocmd("FileChangedShellPost", {
        group = group,
        callback = function(args)
            local count = M.animate_diff(args.buf)
            if count > 0 then
                local name = vim.fn.fnamemodify(vim.api.nvim_buf_get_name(args.buf), ":t")
                vim.notify(
                    string.format("Flowed %d updated line%s into %s", count, count == 1 and "" or "s", name),
                    vim.log.levels.INFO,
                    { title = "AI Agent Update" }
                )
            end
        end,
    })

    vim.api.nvim_create_autocmd({ "InsertEnter", "BufDelete", "BufWipeout" }, {
        group = group,
        callback = function(args)
            M.stop(args.buf)
            if args.event ~= "InsertEnter" then
                snapshots[args.buf] = nil
            end
        end,
    })

    vim.api.nvim_create_user_command("LetterFlowDemo", M.demo, { desc = "Preview 4-corner LetterFlow animation" })
    vim.api.nvim_create_user_command("LetterFlowToggle", M.toggle, { desc = "Toggle LetterFlow animation" })
end

return M
