-- Picking a folder moves this Neovim to it, instead of piling its files on top
-- of the old ones: the old folder's files leave the tab bar and the new folder
-- takes their place. Unsaved files, terminals and files with a running Molten
-- kernel always stay open.
-- Space b o brings a closed file back.
-- Used by Space s p (recent projects), `.` in the file tree and the dashboard.
local M = { kept = {} } -- kept: files of the old folder that stay open

local function real(path)
  return vim.uv.fs_realpath(path) or vim.fs.normalize(path)
end

local function inside(path, dir)
  path, dir = real(path), real(dir)
  return path == dir or vim.startswith(path, dir == "/" and dir or dir .. "/")
end

-- Molten stops a file's Python kernel when the file closes
local function has_kernel(buf)
  local started = vim.iter(vim.api.nvim_get_autocmds { event = "BufUnload" }):any(function(au)
    return (au.command or ""):find("MoltenOnBufferUnload", 1, true) ~= nil
  end)
  if not started then return false end
  local ok, kernels = pcall(vim.api.nvim_buf_call, buf, function() return vim.fn.MoltenRunningKernels(true) end)
  return not ok or #kernels > 0 -- when in doubt, keep the file
end

-- Saved files that do not belong to the folder
local function old_files(dir)
  return vim.tbl_filter(function(buf)
    if not vim.bo[buf].buflisted or vim.bo[buf].buftype ~= "" or vim.bo[buf].modified then return false end
    local name = vim.api.nvim_buf_get_name(buf)
    return name == "" or (not inside(name, dir) and not has_kernel(buf))
  end, vim.api.nvim_list_bufs())
end

function M.open(dir)
  dir = vim.fs.normalize(dir)
  if vim.fn.isdirectory(dir) == 0 then return vim.notify("Folder not found: " .. dir, vim.log.levels.WARN) end
  M.picked = dir

  for _, buf in ipairs(old_files(dir)) do
    -- Closing a file also closes its windows, so give them an empty page first.
    -- It is unlisted (no tab) and the next file you open replaces it.
    for _, win in ipairs(vim.fn.win_findbuf(buf)) do
      vim.api.nvim_win_set_buf(win, vim.api.nvim_create_buf(false, false))
    end
    pcall(vim.cmd.bdelete, buf)
  end

  M.kept = {}
  for _, buf in ipairs(vim.api.nvim_list_bufs()) do
    local name = vim.api.nvim_buf_get_name(buf)
    if vim.bo[buf].buflisted and vim.bo[buf].buftype == "" and name ~= "" and not inside(name, dir) then
      M.kept[buf] = true
    end
  end

  -- also puts the folder in the list of recent projects
  require("project_nvim.project").set_pwd(dir, "picked")
end

-- Recent projects. Enter opens one here, then asks which file.
function M.pick()
  local actions, state = require "telescope.actions", require "telescope.actions.state"
  require("telescope").extensions.projects.projects {
    attach_mappings = function(prompt)
      actions.select_default:replace(function()
        local entry = state.get_selected_entry()
        actions.close(prompt)
        if not entry then return end
        M.open(entry.value)
        require("telescope.builtin").find_files { cwd = entry.value }
      end)
      return true
    end,
  }
end

-- `.` in the file tree
function M.from_tree(state)
  local node = state.tree:get_node()
  if not node then return end
  local dir = node.type == "directory" and node:get_id() or vim.fs.dirname(node:get_id())
  require("neo-tree.sources.filesystem.commands").set_root(state)
  M.open(dir)
end

-- project.nvim goes to the git root whenever you enter a file. Inside a folder
-- you picked yourself, stay in that folder. A file that was kept from
-- the old folder does not take you back there either.
function M.setup()
  local project = require "project_nvim.project"
  local root = project.get_project_root
  project.get_project_root = function()
    if M.kept[vim.api.nvim_get_current_buf()] then return nil end
    if M.picked and inside(vim.fn.expand "%:p:h", M.picked) then return M.picked, "picked" end
    return root()
  end
  vim.keymap.set("n", "<leader>sp", M.pick, { desc = "[S]earch [P]rojects (recent)" })
end

return M
