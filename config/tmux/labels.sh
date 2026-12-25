#!/bin/sh
# Switch the name label on each terminal on or off, and remember the choice.
f=$HOME/.config/tmux/labels-on
if [ -e "$f" ]; then
  rm -f "$f"; tmux set -wg pane-border-status off; tmux display-message "Name labels off"
else
  : > "$f"; tmux set -wg pane-border-status top; tmux display-message "Name labels on"
fi
