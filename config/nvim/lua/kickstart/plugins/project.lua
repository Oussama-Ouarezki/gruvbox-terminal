return {
  "ahmedkhalf/project.nvim",
  event = "VeryLazy",
  config = function()
    require("project_nvim").setup {
      detection_methods = { "lsp", "pattern" },
      patterns = { ".git", "Makefile", "package.json" },
    }
    require("telescope").load_extension "projects"
    require("custom.projects").setup() -- Space s p, and stay in the folder you pick
  end,
}
