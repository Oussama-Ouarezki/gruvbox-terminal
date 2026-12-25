#!/bin/sh
# glow.sh <window id>: the border of the split you entered lights up for a moment.
tmux set -w -t "$1" @edge '#fbf1c7' \; run -bC -d 0.15 "set -wu -t '$1' @edge" 2>/dev/null
exit 0
