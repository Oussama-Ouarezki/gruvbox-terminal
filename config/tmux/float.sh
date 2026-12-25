#!/bin/bash
# The floating terminal (Ctrl+\). It lives in its own hidden tmux next to the normal one, so it keeps
# running while it is hidden and doesn't show up among your terminals.
#   float.sh        show it (runs inside a popup); every terminal window has its own
#   float.sh clean  end the ones whose terminal is gone
IFS=, read -r sock pid id <<< "$TMUX"
t=(env -u TMUX -u TMUX_PANE tmux -S "$(dirname "$sock")/float")
if [ "${1:-}" = clean ]; then
  "${t[@]}" list-sessions -F '#{session_name}' 2>/dev/null | while IFS=- read -r _ p i; do
    if ! kill -0 "$p" 2>/dev/null || { [ "$p" = "$pid" ] && ! tmux has-session -t "\$$i" 2>/dev/null; }; then "${t[@]}" kill-session -t "=f-$p-$i"; fi
  done
  exit 0
fi
exec "${t[@]}" -f ~/.config/tmux/float.conf new-session -A -s "f-$pid-$id" -c "$PWD" -e QUICK_TERM=float fish
