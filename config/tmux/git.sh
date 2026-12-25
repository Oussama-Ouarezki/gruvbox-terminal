#!/bin/sh
# Git branch and GitHub repository of a split, for the tab bar: git.sh <pane id> [folder]
# Runs at every fish prompt and every few seconds. Local files only, no internet.
IFS='	'; set -- "$1" "$2" $(tmux display -p -t "$1" '#{@branch}|#{@repo}	#{pane_current_path}' 2>/dev/null)
d=${2:-$4}
b=$(git -C "$d" symbolic-ref --short -q HEAD 2>/dev/null || git -C "$d" rev-parse --short HEAD 2>/dev/null)
r=
if [ -n "$b" ]; then
  u=$(git -C "$d" config --get-regexp '^remote\..*\.url$' 2>/dev/null | awk '/github\.com[:\/]/{if($1=="remote.origin.url"){o=$2}else if(!f)f=$2}END{print o?o:f}')
  case $u in *github.com*) r=${u#*github.com?}; r=${r#443/}; r=${r%/}; r=${r%.git} ;; esac
fi
b=$(printf %s "$b" | sed 's/#/##/g')
[ "$b|$r" = "$3" ] && exit 0
tmux set -p -t "$1" @branch "$b" \; set -p -t "$1" @repo "$r" 2>/dev/null
exit 0
