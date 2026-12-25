#!/bin/sh
# Ctrl+b P: search your running programs and stop them. Always asks first.
list() {
  ps -U "$(id -u)" -o pid=,pcpu=,rss=,comm=,args= --sort=-pcpu | awk -v me=$$ '
    $4 ~ /^(ps|awk|fzf)$/ || $1 == me { next }
    { pid=$1; cpu=$2; mem=$3/1024; name=$4; $1=$2=$3=$4=""; sub(/^ +/, "")
      printf "%7d  %5.1f%%  %6.0f MB  %-16s  %s\n", pid, cpu, mem, name, $0 }'
}
[ "$1" = list ] && { list; exit; }
while :; do
  out=$(list | fzf --multi --no-tmux --height=100% --layout=reverse --with-shell='sh -c' \
    --prompt='search > ' --delimiter='  +' --no-sort \
    --header="[ Stop: Enter ]   [ Force kill: Ctrl+X ]   [ Refresh: Ctrl+R ]   [ Close: Esc ]
Tab picks several.      PID    CPU       MEMORY  NAME" \
    --color='header:#fabd2f' \
    --bind="ctrl-r:reload(sh '$0' list)" \
    --bind='enter:print(TERM)+accept,ctrl-x:print(KILL)+accept' \
    --bind="click-header:transform:[ \"\$FZF_CLICK_HEADER_LINE\" = 1 ] || exit 0
      c=\$FZF_CLICK_HEADER_COLUMN
      if [ \$c -le 15 ]; then echo 'print(TERM)+accept'
      elif [ \$c -ge 19 ] && [ \$c -le 40 ]; then echo 'print(KILL)+accept'
      elif [ \$c -ge 44 ] && [ \$c -le 62 ]; then echo \"reload(sh '$0' list)\"
      elif [ \$c -ge 66 ]; then echo abort; fi") || exit 0
  sig=$(printf '%s\n' "$out" | head -1)
  picked=$(printf '%s\n' "$out" | sed 1d)
  [ -n "$picked" ] || continue
  clear
  [ "$sig" = KILL ] && what="FORCE KILL (unsaved work is lost)" || what="Stop"
  printf '\033[1;33m%s:\033[0m\n\n%s\n\n' "$what" "$(printf '%s\n' "$picked" | cut -c1-110)"
  printf 'Are you sure?  y = yes, Esc = no '
  tty=$(stty -g); stty -icanon -echo min 1
  a=$(dd bs=16 count=1 2>/dev/null); stty "$tty"; echo
  case $a in y | Y | yes) ;; *) continue ;; esac
  pids=$(printf '%s\n' "$picked" | awk '{print $1}')
  for p in $pids; do kill -s "$sig" "$p" 2>/dev/null; done
  command sleep 1
  for p in $pids; do
    if kill -0 "$p" 2>/dev/null; then echo "  $p is still running. Try Force kill."; else echo "  $p ended."; fi
  done
  command sleep 1.5
done
