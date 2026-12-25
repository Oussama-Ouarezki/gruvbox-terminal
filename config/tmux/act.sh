#!/bin/sh
# Actions shared by the Space menu, `:` commands and Ctrl+w keys.
#   act.sh <action> <pane id> [argument]
D=$HOME/.config/tmux; a=$1; p=$2; arg=$3
export TMUX_PANE=$p # so tmux acts in the window this came from
export PATH="$HOME/.local/bin:$PATH"
get() { tmux display-message -p -t "$p" "$1"; }
q() { printf "'%s'" "$(printf %s "$1" | sed "s/'/'\\\\''/g")"; }
fq() { printf "'%s'" "$(printf %s "$1" | sed "s/\\\\/\\\\\\\\/g; s/'/\\\\'/g")"; } # quote for fish
pop() { # title width height command
  tmux display-popup -t "$p" -E -w "$2" -h "$3" -d "$(get '#{pane_current_path}')" -T " $1 " "$4"
}
run() { # run a command line in the pane, or in a new tab when it is busy
  if [ "$(get '#{?@mode,1,0}')" = 1 ]; then # fish is at the prompt
    [ "$(get '#{pane_in_mode}')" = 1 ] && tmux send-keys -t "$p" -X cancel
    tmux set -p -t "$p" @run "$1"
    tmux send-keys -t "$p" -l "$(printf '\033[777~')"
  else
    tmux new-window -t "$(get '#{session_id}'):" -c "$(get '#{pane_current_path}')" "exec $1"
  fi
}
goto() { # work in folder $1: here when the terminal is free, else in a tab, so a running program is left alone
  [ -d "$1" ] || { tmux display-message "Folder not found: $1"; return; }
  zoxide add -- "$1" 2>/dev/null
  if [ "$(get '#{?@mode,1,0}')" = 1 ]; then run "cd -- $(fq "$1")"; return; fi
  want=$(realpath -- "$1")
  free=$(tmux list-panes -s -t "$(get '#{session_id}')" -F '#{?@mode,1,0} #{pane_id} #{pane_current_path}' |
    while read -r idle id dir; do
      [ "$idle" = 1 ] && [ "$(realpath -- "$dir")" = "$want" ] && echo "$id" && break
    done)
  if [ -n "$free" ]; then tmux select-window -t "$free" \; select-pane -t "$free"
  else tmux new-window -t "$(get '#{session_id}'):" -c "$1"; fi
}
rel() { case $1 in "$PWD"/*) printf %s "${1#"$PWD"/}" ;; *) printf %s "$1" ;; esac; }
F="fzf --no-tmux --height=100% --layout=reverse --border=none --preview-window=right,55%,border-left"
split() { # -h or -v, optional command
  if [ -n "$2" ]; then tmux split-window "$1" -t "$p" -c "$(get '#{pane_current_path}')" "$2"
  else tmux split-window "$1" -t "$p" -c "$(get '#{pane_current_path}')"; fi
}

case $a in
  mkdir) # a new folder where this terminal is, and go there. A name can have / in it, and can begin with ~ or /
    name=$(get '#{@newdir}'); tmux set -pu -t "$p" @newdir
    name=$(printf %s "$name" | sed "s/'[\\]''/'/g; s/^ *//; s/ *\$//"); [ -n "$name" ] || exit 0 # tmux writes ' as '\\''
    case $name in "~") new=$HOME ;; "~/"*) new=$HOME/${name#"~/"} ;; /*) new=$name ;; *) new=$(get '#{pane_current_path}')/$name ;; esac
    if [ -d "$new" ]; then say="is there already"
    elif err=$(mkdir -p -- "$new" 2>&1); then say="is made"
    else tmux display-message -d 5000 "No new folder: ${err##*: }"; exit 0; fi
    if [ "$(get '#{?@mode,1,0}')" = 1 ]; then goto "$new"; say="$say, and you are in it"; fi # a program that runs is left alone
    tmux display-message -d 4000 "Folder $(printf %s "$name" | sed 's/#/##/g') $say" ;;
  # --- pickers; the pick-* half runs inside the popup ---
  files | grep | recent | config | man | findout)
    case $a in
      files) t="Find Files" ;; grep) t="Live Grep" ;; recent) t="Recent Files" ;;
      config) t="Neovim Files" ;; man) t="Help" ;; findout) t="Find in this terminal" ;;
    esac
    pop "$t" 90% 80% "sh $D/act.sh pick-$a '$p'" ;;
  pick-files | pick-config)
    [ "$a" = pick-config ] && cd "$HOME/.config/nvim"
    f=$(fdfind --type f --hidden --exclude .git | $F --prompt='> ' --preview 'bat --color=always --style=numbers --line-range=:200 {}') || exit 0
    [ "$a" = pick-config ] && f=$PWD/$f
    run "nvim $(fq "$f")" ;;
  pick-recent)
    f=$(nvim --headless -u NONE -i "$HOME/.local/state/nvim/shada/main.shada" +'lua for _, f in ipairs(vim.v.oldfiles) do if vim.fn.filereadable(f) == 1 then io.stdout:write(f .. "\n") end end' +qa 2>/dev/null |
      $F --prompt='> ' --no-sort --preview 'bat --color=always --style=numbers --line-range=:200 {}') || exit 0
    run "nvim $(fq "$(rel "$f")")" ;;
  pick-grep)
    R="rg --column --line-number --no-heading --color=always --smart-case --hidden --glob '!.git' --"
    l=$($F --with-shell 'sh -c' --ansi --disabled --prompt='> ' --delimiter=: \
      --bind "change:reload:[ -z {q} ] || $R {q} || true" \
      --preview 'bat --color=always --style=numbers --highlight-line {2} {1}' --preview-window '+{2}/2' </dev/null) || exit 0
    f=${l%%:*}; n=${l#*:}; n=${n%%:*}
    [ -n "$f" ] && run "nvim +$n $(fq "$f")" ;;
  pick-man)
    m=$(man -k . 2>/dev/null | sort | $F --prompt='> ' --preview "echo {} | sed 's/^\\([^ ]*\\) (\\([^)]*\\)).*/\\2 \\1/' | xargs man 2>/dev/null | col -bx | head -200") || exit 0
    run "man $(printf %s "$m" | sed 's/^\([^ ]*\) (\([^)]*\)).*/\2 \1/')" ;;
  pick-findout)
    n=$(tmux capture-pane -p -S - -t "$p" | awk '{printf "%d\t%s\n", NR, $0}' |
      fzf --no-tmux --height=100% --layout=default --border=none --tac --no-sort --delimiter='\t' --with-nth=2 --prompt='> ' | cut -f1)
    [ -n "$n" ] || exit 0
    sh "$D/act.sh" line "$p" "$n" ;;
  line) # put the cursor on output line N
    tmux copy-mode -t "$p" \; send-keys -t "$p" -X history-top \; send-keys -t "$p" -X start-of-line
    [ "$arg" -gt 1 ] && tmux send-keys -t "$p" -N $((arg - 1)) -X cursor-down
    tmux send-keys -t "$p" -X scroll-middle ;;

  # --- everything else ---
  cmdline) tmux display-popup -t "$p" -E -w 60 -h 3 -y 40% -T " Cmdline " "python3 $D/ex.py '$p'" ;;
  output) pop "output - Esc closes" 96% 96% "sh $D/act.sh pick-output '$p'" ;;
  pick-output)
    # through a pipe, so nothing is saved in undo files or sessions
    tmux capture-pane -pJ -S - -t "$p" | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}' |
      nvim -n - -c 'setlocal buftype=nofile noundofile nomodified' -c 'normal! G' \
        -c 'nnoremap <buffer> <nowait> <Esc> <Cmd>qa!<CR>' -c 'nnoremap <buffer> <nowait> q <Cmd>qa!<CR>' ;;
  terms) tmux choose-tree -Zw -t "$p" -F "$(tmux show -gqv @tree)" ;;
  sessions) # Ctrl+Shift+T: argument = the window it was pressed in, then `merge` to start with that
    case $TMUX in */float,*) tmux display-message 'Hide the floating terminal first: Ctrl+\'; exit 0 ;; esac
    c=${arg:-$(get '#{client_name}')}
    tmux display-popup -c "$c" -t "$p" -E -w 96% -h 94% -T " sessions - Esc closes " "python3 $D/pick.py '$c' '$p' $4" ;;
  end) # Ctrl+Shift+Q: this terminal closes with all its tabs, and its session ends
    case $TMUX in */float,*) tmux display-message 'The floating terminal: Ctrl+d ends it, Ctrl+\ hides it'; exit 0 ;; esac
    s=$(get '#{session_id}'); n=$(get '#{session_name}'); c=${arg:-$(get '#{client_name}')}
    tabs=$(tmux list-windows -t "$s" -F '#{?@notes,,x}' | grep -c x)
    busy=$({ tmux list-panes -s -t "$s" -F '#{?#{||:#{@notes},#{@wall}},,#{pane_current_command}}'
      env -u TMUX -u TMUX_PANE tmux -S "$(dirname "${TMUX%%,*}")/float" list-panes -s -t "=f-$(get '#{pid}')-${s#?}" -F '#{pane_current_command}' 2>/dev/null
    } | grep -vxE '|fish|bash|sh|zsh' | sort -u | paste -sd, | sed 's/,/, /g')
    if [ -z "$busy" ] && [ "$tabs" -le 1 ]; then sh "$D/act.sh" endnow "$p" "$s"; exit 0; fi
    ask="Close $n"; [ "$tabs" -le 1 ] || ask="$ask and its $tabs tabs"
    [ -z "$busy" ] || ask="$ask? Still running: $busy"
    tmux confirm-before -b -t "$c" -p " $ask  -  y closes it, any other key keeps it " "run-shell -b \"sh '$D/act.sh' endnow '$p' '$s'\"" ;;
  endnow) # argument: the session
    tmux kill-session -t "$arg" ;;
  lastsession) tmux switch-client -l 2>/dev/null || tmux display-message "No other session" ;;
  detach) tmux detach-client ;;
  close) tmux kill-pane -t "$p" ;;
  keys) pop "cheatsheet - Esc closes" 94% 94% "python3 $D/cheat.py ${arg:-vim}" ;;
  commands) sh "$D/act.sh" keys "$p" tmux ;;
  goto) goto "$arg" ;;
  edit) run "nvim $(fq "$arg")" ;;
  projects) pop "recent projects - Esc closes" 60% 60% "sh $D/sessions.sh '$p'" ;;
  lazygit)
    if git -C "$(get '#{pane_current_path}')" rev-parse 2>/dev/null; then pop "lazygit - Esc closes" 90% 90% lazygit
    else tmux display-message "Not a git project"; fi ;;
  tree) pop "go to a folder - Esc closes" 60% 80% "sh $D/tree.sh '$p'" ;;
  float) tmux display-popup -t "$p" -E -w 80% -h 75% -d "$(get '#{pane_current_path}')" -T ' floating terminal - Ctrl+\ hides it ' "bash $D/float.sh" ;;
  newtab) tmux new-window -t "$(get '#{session_id}'):" -c "$(get '#{pane_current_path}')" ;;
  hterm) split -v ;;
  vterm) split -h ;;
  autosplit) if [ "$(get '#{e|>=:#{pane_width},#{e|*:#{pane_height},2}}')" = 1 ]; then split -h; else split -v; fi ;;
  dashboard) [ "$(get '#{?@mode,1,0}')" = 1 ] && run "command clear; python3 $D/greet.py" ;;
  menu) tmux source-file "$D/menus/leader.conf" ;;
  menu-s | menu-t | menu-q) tmux source-file "$D/menus/leader-${a#menu-}.conf" ;;
  run) run "$arg" ;;

  win) # Ctrl+w
    case $arg in
      v) split -h ;; s) split -v ;;
      h) tmux select-pane -L -t "$p" ;; j) tmux select-pane -D -t "$p" ;;
      k) tmux select-pane -U -t "$p" ;; l) tmux select-pane -R -t "$p" ;;
      w) tmux select-pane -t "$(get '#{window_id}').+" ;; p) tmux last-pane -t "$(get '#{window_id}')" ;;
      c | q) tmux kill-pane -t "$p" ;;
      o) [ "$(get '#{window_panes}')" -gt 1 ] && tmux kill-pane -a -t "$p" ;;
      =) tmux select-layout -t "$p" -E ;;
      T) tmux break-pane -s "$p" ;;
      x | r) tmux swap-pane -D -s "$p" ;;
      H) tmux swap-pane -s "$p" -t '{left-of}' ;; J) tmux swap-pane -s "$p" -t '{down-of}' ;;
      K) tmux swap-pane -s "$p" -t '{up-of}' ;; L) tmux swap-pane -s "$p" -t '{right-of}' ;;
      +) tmux resize-pane -t "$p" -D 5 ;; -) tmux resize-pane -t "$p" -U 5 ;;
      '>') tmux resize-pane -t "$p" -R 5 ;; '<') tmux resize-pane -t "$p" -L 5 ;;
      _ | '|') tmux resize-pane -Z -t "$p" ;;
    esac 2>/dev/null ;;
esac
exit 0
