# The command line works like Neovim: insert, normal, visual and replace mode.
# In tmux, normal mode carries on into the terminal's output (tmux copy mode),
# and has Neovim's `:` commands, Ctrl+w windows and Space (leader) keys.
# Turn it all off with `set -Ux NO_VIM 1`, or delete this file.
status is-interactive; or exit
set -q NO_VIM; and exit

set -g fish_key_bindings fish_vi_key_bindings
set -g fish_escape_delay_ms 10

# --- Cursor: thin line in insert, block in normal, underline in replace ---
# fish's own version bypasses tmux and would get splits mixed up
function fish_vi_cursor
end
set -g __vim_dir ~/.config/tmux
set -g __vim_tmux no
if set -q TMUX; and set -q TMUX_PANE; and not set -q NVIM; and not functions -q __fancy_quick_close
    set __vim_tmux yes
    set -g theme_display_vi no # the mode is shown in the tab bar instead
end
function __vim_mode --on-variable fish_bind_mode --on-event fish_prompt
    set -l name INSERT
    switch "$fish_bind_mode"
        case default
            set name NORMAL
            printf '\e[2 q'
        case visual
            set name VISUAL
            printf '\e[2 q'
        case replace replace_one
            set name REPLACE
            printf '\e[4 q'
        case '*'
            printf '\e[6 q'
    end
    if test $__vim_tmux = yes; and test "$name" != "$__vim_shown"
        set -g __vim_shown $name
        tmux set -p -t $TMUX_PANE @mode $name \; set -p -t $TMUX_PANE @shown $name 2>/dev/null
    end
end
function __vim_running --on-event fish_preexec
    printf '\e[0 q'
    if test $__vim_tmux = yes
        set -g __vim_shown ''
        # @cmd names this terminal among the past ones (Ctrl+n). Not with a space in front, or in private mode.
        if set -q fish_private_mode; or string match -qr '^\s' -- "$argv[1]"
            tmux set -pu -t $TMUX_PANE @mode 2>/dev/null
        else
            tmux set -pu -t $TMUX_PANE @mode \; set -p -t $TMUX_PANE @cmd (string split -m1 \n -- $argv[1])[1] 2>/dev/null
        end
    end
end

# --- Shortcuts from fancy.fish also work while typing (insert mode) ---
bind -M insert \cr __fancy_fzf_history
bind -M insert \cl __fancy_clear
bind -M insert \ct __fancy_fzf_file
bind -M insert \et __fancy_fzf_file
bind -M insert \ec __fancy_fzf_cd
bind -e \ec
bind -e \cr # Ctrl+r is redo in normal mode
bind -M insert \b backward-kill-word
bind -M insert \e\[127\;5u backward-kill-word
bind -M insert \\ __fancy_tree
bind \\ __fancy_tree
if functions -q __fancy_quick_close # floating terminal: Esc in normal mode hides it
    bind \e __fancy_quick_close
end

# --- Yank and paste use the system clipboard, like clipboard=unnamedplus ---
function __vim_yank
    if test "$argv[1]" = line
        commandline | string collect | fish_clipboard_put
    else
        commandline --current-selection | string collect | fish_clipboard_put
    end
end
function fish_clipboard_put
    if type -q xsel
        xsel --clipboard --input 2>/dev/null
    else if type -q xclip
        xclip -selection clipboard 2>/dev/null
    end
    set -g __vim_kill "$fish_killring[1]"
    set -g __vim_char ''
end
function __vim_x # x remembers the letter, so xp swaps two letters
    set -l c (string sub -s (math (commandline -C) + 1) -l 1 -- (commandline | string collect))
    test -n "$c"; and set -g __vim_char $c; and set -g __vim_kill "$fish_killring[1]"
    commandline -f delete-char forward-single-char backward-char
end
function __vim_paste # p gives what you deleted or copied last
    if test "$argv[1]" = after; and test (commandline -C) -lt (string length -- (commandline | string collect) | head -1)
        commandline -C (math (commandline -C) + 1)
    end
    if test -n "$fish_killring[1]"; and test "$fish_killring[1]" != "$__vim_kill"
        commandline -i -- $fish_killring[1]
    else if test -n "$__vim_char"
        commandline -i -- $__vim_char
    else
        fish_clipboard_paste
    end
    commandline -f repaint
end
bind yy '__vim_yank line'
bind Y '__vim_yank line'
bind -M visual -m default y '__vim_yank; commandline -f end-selection repaint-mode'
bind p '__vim_paste after'
bind P __vim_paste
bind x __vim_x
bind -M visual e forward-single-char forward-word backward-char # stop on the last letter

# Ctrl+x Ctrl+e or Space e: edit this command in the real Neovim
bind -M insert \cx\ce edit_command_buffer
bind \cx\ce edit_command_buffer

test $__vim_tmux = yes; or exit

# --- From normal mode into the output above ---
function __vim_out # argv: tmux copy mode commands
    tmux copy-mode -t $TMUX_PANE
    for c in $argv
        eval tmux send-keys -t $TMUX_PANE -X $c
    end
end
function __vim_up
    if test (commandline -L) -gt 1
        commandline -f up-line
    else
        __vim_out cursor-up
    end
end
bind k __vim_up
bind gg '__vim_out history-top start-of-line'
bind \cu '__vim_out "-N 7 cursor-up"'
bind \cb '__vim_out page-up'
bind \cy '__vim_out scroll-up'
bind \{ '__vim_out previous-paragraph'
bind H '__vim_out top-line'
bind M '__vim_out middle-line'
bind V '__vim_out start-of-line select-line'
bind n '__vim_out search-again'
bind / "tmux copy-mode -t $TMUX_PANE; tmux send-keys -t $TMUX_PANE /"
bind \? "tmux copy-mode -t $TMUX_PANE; tmux send-keys -t $TMUX_PANE ?"

# --- Tabs, `:` and windows ---
bind \t 'tmux next-window'
bind \e\[Z 'tmux previous-window'
bind gt 'tmux next-window'
bind gT 'tmux previous-window'
bind -e --preset :q 2>/dev/null
bind : "tmux display-popup -t $TMUX_PANE -E -w 60 -h 3 -y 40% -T ' Cmdline ' 'python3 ~/.config/tmux/ex.py \"$TMUX_PANE\"'"
for k in v s h j k l w p c q o = T x r H J K L + - \< \> _ \|
    bind \cw$k "sh $__vim_dir/act.sh win $TMUX_PANE '$k'"
end

# --- Space: the leader key. Wait a moment and the menu opens ---
function __vim_leader
    set -l act (bash $__vim_dir/leader.sh)
    switch "$act"
        case ''
        case edit
            edit_command_buffer
        case tree
            __fancy_tree
        case '*'
            sh $__vim_dir/act.sh $act $TMUX_PANE
    end
    commandline -f repaint
end
bind ' ' __vim_leader

# --- Requests from tmux (not typed by hand) ---
function __vim_run # run the command left in @run
    set -l c (tmux show -pqv -t $TMUX_PANE @run | string collect)
    tmux set -pu -t $TMUX_PANE @run
    test -n "$c"; or return
    if string match -q 'cd -- *' -- $c # going to a folder keeps what you were typing
        eval $c
        commandline -f repaint
        return
    end
    commandline -r -- $c
    commandline -f execute
end
for m in default insert visual replace
    bind -M $m -m insert \e\[777~ __vim_run
    bind -M $m -m insert \e\[778~ repaint-mode
    bind -M $m -m insert \e\[779~ end-of-line repaint-mode
end
