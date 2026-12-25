return {
	"folke/noice.nvim",
	event = "VeryLazy",
	opts = {},
	dependencies = {
		"MunifTanjim/nui.nvim",
		{
			"rcarriga/nvim-notify",
			config = function()
				require("notify").setup({ background_colour = "#282828" })
				vim.notify = require("notify")
				vim.keymap.set("n", "<leader>un", function()
					require("notify").dismiss({ silent = true, pending = true })
				end, { desc = "Dismiss Notifications" })
			end,
		},
	}
}
