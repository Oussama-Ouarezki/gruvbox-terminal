-- neo-tree as a folder picker for the shell. Started by the `\` key in fish and
-- by Ctrl+b e in tmux as:  FANCY_PICK=<file> nvim -u <this file>
-- It loads only what the tree needs, so it opens much faster than full Neovim.
vim.g.mapleader = " "
vim.o.termguicolors, vim.o.cursorline, vim.o.showmode = true, true, false
vim.o.laststatus, vim.o.cmdheight, vim.o.ignorecase, vim.o.smartcase = 3, 1, true, true
for _, p in ipairs { "plenary.nvim", "nui.nvim", "nvim-web-devicons", "gruvbox-material", "neo-tree.nvim" } do
  vim.opt.rtp:prepend(vim.fn.stdpath "data" .. "/lazy/" .. p)
end
vim.g.gruvbox_material_background = "soft"
vim.g.gruvbox_material_transparent_background = 1
vim.g.gruvbox_material_colors_override = vim.tbl_extend("force", vim.empty_dict(), require "custom.look")
vim.cmd.colorscheme "gruvbox-material"
vim.o.statusline = " %#Title#.%#Normal# go  %#Title#Enter%#Normal# open  %#Title#A%#Normal# new folder  %#Title#Bksp%#Normal# up  "
  .. "%#Title#/%#Normal# find  %#Title#D%#Normal# folders  %<%#Title#H%#Normal# hidden  %#Title#Esc%#Normal# close"

local function finish(kind, path)
  vim.fn.writefile({ kind, path }, vim.env.FANCY_PICK)
  vim.cmd "qa!"
end
local function here(state)
  local node = state.tree:get_node()
  if not node then return end
  local path = node:get_id()
  finish("dir", node.type == "directory" and path or vim.fs.dirname(path))
end
local function open(state)
  local node = state.tree:get_node()
  if node and node.type == "file" then return finish("file", node:get_id()) end
  require("neo-tree.sources.filesystem.commands").open(state)
end
local function quit() vim.cmd "qa!" end

-- neo-tree selects the best match only for files; do the same for folders (D)
local function select_best_folder(state)
  if state.fuzzy_finder_mode ~= "directory" or not state.search_pattern or not state.tree then return end
  local names, ids = {}, {}
  local function walk(parent)
    for _, node in ipairs(state.tree:get_nodes(parent)) do
      if node.type == "directory" then
        if parent and not ids[node.name] then
          names[#names + 1], ids[node.name] = node.name, node:get_id()
        end
        walk(node:get_id())
      end
    end
  end
  walk(nil)
  local best = vim.fn.matchfuzzy(names, state.search_pattern)[1]
  if best then require("neo-tree.ui.renderer").focus_node(state, ids[best], true) end
end

require("neo-tree").setup {
  event_handlers = { { event = "after_render", handler = select_best_folder } },
  filesystem = {
    bind_to_cwd = false,
    window = {
      mappings = {
        ["."] = here, ["<cr>"] = open, ["<2-LeftMouse>"] = open, ["l"] = open, ["h"] = "close_node",
        ["q"] = quit, ["<esc>"] = quit, ["\\"] = quit,
        -- keep the match selected after Enter, so `.` goes to it
        ["/"] = { "fuzzy_finder", config = { keep_filter_on_submit = true } },
        ["A"] = { "add_directory", config = { insert_as = "sibling", show_path = "relative" } }, -- new folder: in the open folder under the cursor, otherwise beside it
        ["D"] = { "fuzzy_finder_directory", config = { keep_filter_on_submit = true } },
      },
    },
  },
}
vim.api.nvim_create_autocmd("VimEnter", {
  callback = function()
    require("neo-tree.command").execute { position = "current", dir = vim.fn.getcwd() }
  end,
})
