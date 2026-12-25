-- Ctrl+h/j/k/l: move between Neovim splits, then on into tmux panes at the edge.
-- The matching half is in ~/.config/tmux/tmux.conf
local edge = { h = "left", j = "bottom", k = "top", l = "right" }
local flag = { h = "-L", j = "-D", k = "-U", l = "-R" }

local function move(dir)
  local before = vim.api.nvim_get_current_win()
  vim.cmd.wincmd(dir)
  if vim.env.TMUX and before == vim.api.nvim_get_current_win() then
    vim.fn.system {
      "tmux", "if-shell", "-F", "-t", vim.env.TMUX_PANE,
      "#{||:#{window_zoomed_flag},#{pane_at_" .. edge[dir] .. "}}",
      "", "select-pane -t " .. vim.env.TMUX_PANE .. " " .. flag[dir],
    }
  end
end

for dir, where in pairs(edge) do
  vim.keymap.set({ "n", "t" }, "<C-" .. dir .. ">", function() move(dir) end, { desc = "Focus " .. where .. " split/tmux pane" })
end
