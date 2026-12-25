--- @sync entry
-- Esc: first clears a selection, filter or search, then quits
return {
	entry = function()
		local t = cx.active
		if t.mode.is_visual or #t.selected > 0 or t.current.files.filter or t.finder or t.current.cwd.is_search then
			ya.emit("escape", {})
		else
			ya.emit("quit", { no_cwd_file = true })
		end
	end,
}
