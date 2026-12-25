#!/bin/sh
# Ctrl+b y: the file manager in a tab. "." opens a terminal in that folder, Esc closes the tab.
t=$(mktemp) || exit 1
tmux set -p -t "$TMUX_PANE" @name files \; set -p -t "$TMUX_PANE" @shown FILES
yazi --cwd-file="$t"; d=$(cat "$t"); rm -f "$t"
[ -n "$d" ] && [ -d "$d" ] || exit 0
tmux set -pu -t "$TMUX_PANE" @name \; set -pu -t "$TMUX_PANE" @shown
cd "$d" && exec fish
