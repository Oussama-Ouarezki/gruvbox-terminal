-- Esc (Caps Lock) closes the window you are in when it is only a helper:
-- floating windows, help, quickfix, man pages, git status, floating terminal.
-- In a normal file it does what it did before: clear the search highlight.
-- It never closes a file and never quits Neovim.
local helpers = {
  help = true, qf = true, man = true, checkhealth = true, notify = true, lspinfo = true,
  fugitive = true, fugitiveblame = true, git = true, toggleterm = true,
}

vim.keymap.set("n", "<Esc>", function()
  vim.cmd "nohlsearch"
  if vim.fn.getcmdwintype() ~= "" then return vim.cmd "quit" end
  local floating = vim.api.nvim_win_get_config(0).relative ~= ""
  if floating or helpers[vim.bo.filetype] then
    pcall(vim.api.nvim_win_close, 0, false) -- refuses to close the last window
  end
end, { desc = "Close helper window / clear search" })

-- Without this, one Esc in a terminal waited two seconds for a second one
pcall(vim.keymap.del, "t", "<Esc><Esc>")

-- lazygit needs Esc for itself: it goes back, then closes
vim.api.nvim_create_autocmd("FileType", {
  pattern = "lazygit",
  callback = function(ev) vim.keymap.set("t", "<Esc>", "<Esc>", { buffer = ev.buf, nowait = true }) end,
})

-- These have their own q to clean up, so Esc presses that
vim.api.nvim_create_autocmd("FileType", {
  pattern = { "lazy", "NeogitStatus", "NeogitLogView", "NeogitCommitView" },
  callback = function(ev)
    vim.schedule(function()
      if vim.api.nvim_buf_is_valid(ev.buf) then
        vim.keymap.set("n", "<Esc>", "q", { buffer = ev.buf, remap = true, nowait = true })
      end
    end)
  end,
})
