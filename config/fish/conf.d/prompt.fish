# Gruvbox Rainbow prompt from https://starship.rs/presets/gruvbox-rainbow (~/.config/starship.toml)
# Delete this file to get the old prompt back.
status is-interactive; or exit
if test -x ~/.local/bin/starship
    ~/.local/bin/starship init fish --print-full-init | source
    function fish_mode_prompt # the mode is in the tab bar and in the cursor shape
    end
end
# Tell the tab bar about the git branch and GitHub repository right away
if set -q TMUX; and set -q TMUX_PANE; and not set -q NVIM
    function __fancy_git --on-event fish_prompt
        sh ~/.config/tmux/git.sh $TMUX_PANE $PWD
    end
end
