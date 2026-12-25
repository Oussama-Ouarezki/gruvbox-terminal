#!/bin/sh
# Ctrl+b e: pick a folder or file in the tree, open it in the terminal you are in.
#   tree.sh <pane id>
p=${1:-$(tmux display-message -p '#{pane_id}')}
t=$(mktemp) || exit 1
FANCY_PICK=$t nvim -n -i NONE -u "$HOME/.config/nvim/lua/custom/shell_tree.lua"
kind=$(sed -n 1p "$t"); path=$(sed -n 2p "$t"); rm -f "$t"
case $kind in
  dir) sh "$HOME/.config/tmux/act.sh" goto "$p" "$path" ;;
  file) sh "$HOME/.config/tmux/act.sh" edit "$p" "$path" ;;
esac
