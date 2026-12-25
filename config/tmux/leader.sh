#!/bin/bash
# Reads the keys after Space in fish's normal mode and prints the action.
# Like Neovim's timeoutlen: after 0.4 s without a key, the menu opens instead.
k() { IFS= read -rsn1 -t "${1:-0.4}" key </dev/tty; }
k || { echo menu; exit; }
one=$key
case $one in
  ' ') echo terms ;;  /) echo findout ;;  c) echo close ;;  e) echo edit ;;  o) echo output ;;
  '|') echo vterm ;;  -) echo hterm ;;  S) echo autosplit ;;
  '\') echo tree ;;   '?') echo keys ;;  n) echo note ;;  N) echo wall ;;  h) echo history ;;
  s) k || { echo "menu-s"; exit; }
    case $key in f) echo files ;; g) echo grep ;; .) echo recent ;; n) echo config ;; k) echo keys ;;
      h) echo man ;; p) echo projects ;; /) echo findout ;; s) echo menu ;; c) echo commands ;; esac ;;
  l) k || { echo menu; exit; }; [ "$key" = g ] && echo lazygit ;;
  t) echo newtab ;;
  T) k || { echo "menu-t"; exit; }
    case $key in f) echo float ;; t) echo hterm ;; v) echo vterm ;; esac ;;
  q) k || { echo "menu-q"; exit; }
    case $key in s | S) echo sessions ;; l) echo lastsession ;; d) echo detach ;; esac ;;
  d) k && [ "$key" = a ] && echo dashboard ;;
esac
