# Fancy + productive terminal. Delete this file to undo everything in it.
status is-interactive; or exit

# --- Start tmux automatically (run `set -Ux NO_TMUX 1` to turn off) ---
# Also in GNOME Terminal, but not in terminals inside Neovim or VS Code
set -l __fancy_term no
test "$TERM" = xterm-kitty; and set -q KITTY_WINDOW_ID; and set __fancy_term yes
set -q GNOME_TERMINAL_SCREEN; and not set -q NVIM; and test "$TERM_PROGRAM" != vscode; and set __fancy_term yes
if test $__fancy_term = yes; and not set -q TMUX; and not set -q NO_TMUX; and command -q tmux
    set -g __fancy_autotmux 1
    function __fancy_start_tmux --on-event fish_prompt
        functions -e __fancy_start_tmux
        # Go on with the terminal you closed last, otherwise make a new one
        set -l name (tmux list-sessions -F '#{session_attached} #{?session_last_attached,#{session_last_attached},0} #{session_name}' 2>/dev/null | string replace -rf '^0 ' '' | sort -rn | string replace -r '^\d+ ' '' | string match -v desk)[1]
        if test -n "$name"
            tmux attach-session -t "=$name" \; display-message -d 6000 "Welcome back: this is your earlier session. Ctrl+b X ends it."
        else
            set -l n 1
            while tmux has-session -t "=term$n" 2>/dev/null
                set n (math $n + 1)
            end
            set name term$n
            tmux new-session -s $name
        end
        # Close the window when the session ended; keep a shell after detach or failure
        if test $status -eq 0; and not tmux has-session -t "=$name" 2>/dev/null
            exit
        end
    end
end

# --- Welcome card in every new tab, not in splits or popups ---
function fish_greeting
    set -q __fancy_autotmux; and return
    if set -q TERM_AGAIN # a past terminal that you opened again: its text is there already
        set -e TERM_AGAIN
        return
    end
    functions -q __fancy_quick_close; and return
    if set -q TMUX; and set -q TMUX_PANE
        test (tmux display-message -p -t "$TMUX_PANE" '#{window_panes}') = 1; or return
    end
    command -q fastfetch; or return
    # Animated; `set -Ux NO_ANIM 1` shows it plainly
    if set -q NO_ANIM
        fastfetch
    else
        python3 ~/.config/tmux/greet.py
        set -g __fancy_card 1
    end
end

# The welcome card takes another form when the terminal gets another size: the text beside the picture, or below it. What you did after it stays
function __fancy_card_fit --on-signal WINCH
    set -l typed (commandline)
    set -q __fancy_card; and test (count $typed) -le 1; and test (string length -- "$typed") -lt 20; or return
    python3 ~/.config/tmux/greet.py --fit
    switch $status
        case 0
            commandline -f repaint
        case 2 # it isn't there any more
            set -e __fancy_card
    end
end

# clear and Ctrl+l empty the terminal, but the welcome card stays on top
function clear --description "Empty the terminal, the welcome card stays (command clear = everything)"
    if set -q __fancy_card; and isatty stdout; and not set -q argv[1]
        python3 ~/.config/tmux/greet.py --clear-all
    else
        command clear $argv
    end
end
function __fancy_clear
    if set -q __fancy_card
        python3 ~/.config/tmux/greet.py --clear
    else
        echo -n (command clear | string replace \e\[3J "")
    end
    commandline -f repaint
end
bind \cl __fancy_clear

# The picture again:  lake   lake room   lake mountain snow 22   (a place, a weather and an hour; lake auto = back to normal)
function lake --description "The welcome card, with the weather you want"
    if test "$argv" = menu # which pictures take turns, and how long each one stays (Ctrl+b A)
        python3 ~/.config/tmux/pictures.py menu
        return
    end
    python3 ~/.config/tmux/greet.py $argv
    set -g __fancy_card 1
end
complete -c lake -f -a "lake sea mountain room boat clear clouds wind rain storm rainbow snow fog aurora stars fireflies auto menu"

# --- Better versions of everyday commands ---
if command -q eza
    alias ls="eza --icons=never --group-directories-first"
    alias ll="eza -l --icons=never --git --group-directories-first"
    alias la="eza -la --icons=never --git --group-directories-first"
    alias lt="eza --tree --level=2 --icons=never --group-directories-first"
end
if command -q bat
    set -gx BAT_THEME gruvbox-dark
    alias cat="bat --paging=never --style=plain"
end
# Esc closes btop, less, man and git log too (see ~/.config/tmux/esc.py)
fish_add_path -gP ~/.config/tmux/escbin
alias btop="python3 ~/.config/tmux/esc.py btop"
abbr -a -g v nvim
abbr -a -g lg lazygit
abbr -a -g gs git status
abbr -a -g gd git diff

# --- fzf: Ctrl+R history, Alt+T files (Ctrl+T too in the floating terminal), Alt+C folders ---
if command -q fzf
    set -gx FZF_DEFAULT_OPTS "--height=60% --layout=reverse --border=rounded --color=bg+:#3c3836,fg:#ebdbb2,fg+:#fbf1c7,hl:#fabd2f,hl+:#fe8019,border:#fabd2f,prompt:#fe8019,pointer:#fb4934,marker:#b8bb26,info:#83a598,spinner:#8ec07c,header:#928374"
    if command -q fdfind
        set -gx FZF_DEFAULT_COMMAND "fdfind --type f --hidden --exclude .git"
        set -gx FZF_CTRL_T_COMMAND "$FZF_DEFAULT_COMMAND"
        set -gx FZF_ALT_C_COMMAND "fdfind --type d --hidden --exclude .git"
    end
    set -gx FZF_CTRL_T_OPTS "--preview 'bat --color=always --style=numbers --line-range=:200 {}'"
    # fzf's own fish setup needs fish 3.4+, so these are small equivalents
    function __fancy_fzf_history
        set -l pick (history --null | fzf --read0 --no-sort --scheme=history --prompt='history > ' --query=(commandline | string collect) | string collect)
        test -n "$pick"; and commandline -r -- $pick
        commandline -f repaint
    end
    function __fancy_fzf_file
        set -l pick (eval $FZF_CTRL_T_COMMAND | eval "fzf --multi --prompt='files > ' $FZF_CTRL_T_OPTS")
        test (count $pick) -gt 0; and commandline -i -- (string escape -- $pick | string join ' ')' '
        commandline -f repaint
    end
    function __fancy_fzf_cd
        set -l pick (eval $FZF_ALT_C_COMMAND | fzf --prompt='cd > ' --preview 'eza --tree --level=1 --icons=never --color=always {}')
        test -n "$pick"; and cd -- $pick
        commandline -f repaint
    end
    bind \cr __fancy_fzf_history
    bind \ct __fancy_fzf_file
    bind \et __fancy_fzf_file
    bind \ec __fancy_fzf_cd
end

# --- `\` on an empty line opens the neo-tree picker, same key as in Neovim ---
function __fancy_tree
    set -l typed (commandline | string collect)
    if test -n "$typed"; or not test -f ~/.config/nvim/lua/custom/shell_tree.lua
        commandline -i \\
        return
    end
    set -l tmp (mktemp)
    FANCY_PICK=$tmp nvim -n -i NONE -u ~/.config/nvim/lua/custom/shell_tree.lua
    set -l pick (command cat $tmp)
    rm -f $tmp
    switch "$pick[1]"
        case dir
            cd -- $pick[2]
        case file
            commandline -r -- "nvim "(string escape -- $pick[2])
            commandline -f execute
            return
    end
    commandline -f repaint
end
bind \\ __fancy_tree

# --- Floating terminal (Ctrl+\): Esc on an empty line hides it too; Ctrl+d or `exit` ends it ---
if set -q QUICK_TERM
    set -e QUICK_TERM
    function __fancy_quick_close
        tmux detach-client
    end
    function __fancy_quick_esc
        set -l typed (commandline | string collect)
        if commandline --paging-mode; or test -n "$typed"
            commandline -f cancel
        else
            tmux detach-client
        end
    end
    bind \e __fancy_quick_esc
end

# --- `tclean` ends sessions left running in the background ---
function tclean
    set -l old (tmux list-sessions -F '#{session_attached} #{session_name}' 2>/dev/null | string replace -rf '^0 ' '')
    if test -z "$old[1]"
        echo "No background sessions."
        return
    end
    for n in $old
        echo "  $n: "(tmux list-panes -s -t "=$n" -F '#{b:pane_current_command} in #{b:pane_current_path}' | string join ', ')
    end
    echo -n "End these sessions and what runs in them?  y = yes, Esc = no "
    set -l answer (bash -c 'read -rsn1 k; printf %s "$k"')
    echo
    if string match -qi y -- "$answer"
        for n in $old
            tmux kill-session -t "=$n"
        end
    end
end

# Ctrl+Backspace deletes a word
bind \b backward-kill-word
bind \e\[127\;5u backward-kill-word

# --- zoxide: `z name` jumps to a folder, `zi` lets you pick ---
command -q zoxide; and zoxide init fish | source

# --- `cheat` shows the shortcut cheatsheet ---
alias cheat="python3 ~/.config/tmux/cheat.py"

# y: the Yazi file manager. "." goes to the folder you are in, Esc leaves without moving.
function y --description "File manager"
    set -l t (mktemp)
    yazi $argv --cwd-file=$t
    set -l d (cat $t)
    rm -f $t
    test -n "$d" -a -d "$d"; and cd $d
end
