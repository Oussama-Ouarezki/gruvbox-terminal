#!/bin/bash
# theme.sh <rounded|slanted|arrows|tall|lines|icons>: changes the look of the bar at once and remembers it.
cd ~/.config/tmux || exit 1
now=$(sed -n 's|.*themes/\(.*\)\.conf$|\1|p' theme.conf); icons=$(sed -n 's/^set -g @icons //p' theme.conf)
if [ "$1" = icons ]; then [ "$icons" = 1 ] && icons=0 || icons=1
elif [ -f "themes/$1.conf" ]; then now=$1
else echo "There is no theme called $1"; exit 1; fi
printf '# Written by theme.sh (Ctrl+b Y)\nset -g @icons %s\nset -g @theme %s\nsource-file ~/.config/tmux/themes/%s.conf\n' "$icons" "$now" "$now" > theme.conf
tmux source-file ~/.config/tmux/theme.conf
[ "$now" = lines ] || tmux set -g pane-border-lines heavy
