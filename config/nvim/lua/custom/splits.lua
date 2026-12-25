-- Space splits, the same keys as in the terminal (tmux). Ctrl+w keys still work.
local map = vim.keymap.set
map("n", "<leader>|", "<Cmd>vsplit<CR>", { desc = "Split beside" })
map("n", "<leader>-", "<Cmd>split<CR>", { desc = "Split below" })
map("n", "<leader>S", function()
  -- like Pop's tiling: letters are about twice as tall as they are wide
  local wide = vim.api.nvim_win_get_width(0) >= 2 * vim.api.nvim_win_get_height(0)
  vim.cmd(wide and "vsplit" or "split")
end, { desc = "Split the longer side" })
