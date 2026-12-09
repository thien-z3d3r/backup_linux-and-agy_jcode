-- ====================================
-- |  _ \| |_   _  __ _(_)_ __  ___
-- | |_) | | | | |/ _` | | '_ \/ __|
-- |  __/| | |_| | (_| | | | | \__ \
-- |_|   |_|\__,_|\__, |_|_| |_|___/
--                |___/
-- ===================================
local ok, onedark = pcall(require, "onedark")
if ok then
    onedark.setup({
        style = "darker",
        transparent = false,
        term_colors = true,
        ending_tildes = false,
        code_style = {
            comments = "italic",
            keywords = "bold",
            functions = "none",
            strings = "none",
            variables = "none",
        },
        diagnostics = {
            darker = true,
            undercurl = true,
            background = true,
        },
        highlights = {
            FloatBorder = { fg = "#51afef", bg = "#1f2329" },
            NormalFloat = { bg = "#1f2329" },
            WinSeparator = { fg = "#2c323c" },
            CursorLine = { bg = "#262b35" },
            CursorLineNr = { fg = "#61afef", fmt = "bold" },
        },
    })
    onedark.load()
else
    vim.cmd("colorscheme onedark")
end

vim.o.cursorline = true
vim.o.winborder = "rounded"
