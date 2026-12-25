#!/bin/sh
# Ctrl+b f: recent projects. The folder you pick opens in the terminal you are in.
#   sessions.sh <pane id>
p=${1:-$(tmux display-message -p '#{pane_id}')}
pick=$({
  tac "${XDG_DATA_HOME:-$HOME/.local/share}/nvim/project_nvim/project_history" 2>/dev/null # Neovim's, newest first
  zoxide query -l 2>/dev/null | head -100
} | awk '!seen[$0]++ && !/^\/tmp(\/|$)/' | while IFS= read -r d; do
  [ -d "$d" ] && case $d in "$HOME"/*) printf '~%s\n' "${d#"$HOME"}" ;; *) printf '%s\n' "$d" ;; esac
done | { cat; tmux list-sessions -F 'session: #{session_name}'; } |
  fzf --reverse --no-tmux --height=100% --prompt='go to > ') || exit 0
case $pick in
  'session: '*) exec tmux switch-client -t "=${pick#session: }" ;;
  '~'*) pick=$HOME${pick#'~'} ;;
esac
exec sh "$HOME/.config/tmux/act.sh" goto "$p" "$pick"
