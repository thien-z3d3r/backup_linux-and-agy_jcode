-- AI-Agent-Driven Development & LetterFlow Animation entry point
local M = {}

function M.setup()
    require("ai.letterflow").setup()
    require("ai.agents").setup()
end

return M
