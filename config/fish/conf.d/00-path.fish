# Programs installed for this user
set -l dirs ~/.local/share/nvim/mason/bin ~/.local/bin
for d in $dirs
    test -d $d; and fish_add_path -gP $d
end
set -q EDITOR; or set -gx EDITOR nvim
