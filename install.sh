#!/bin/bash
# Installs this terminal: kitty, tmux, fish, Starship, Neovim, Yazi and the other programs, with their Gruvbox settings.
#   ./install.sh             everything (safe to run again, for example after `git pull`)
#   ./install.sh --no-nvim   keep your own Neovim settings
#   ./install.sh --links     only connect the settings, install no programs
#   ./install.sh --yes       don't ask questions
#   ./install.sh --update    get the newest version from GitHub, then the same as without it; your look and your bar stay
#   ./install.sh --uninstall take the settings away again and put your old ones back
# Settings you already have are moved to ~/.gruvbox-terminal-backup, never deleted. The programs go into ~/.local.
set -Eeuo pipefail
trap 'echo; echo "The installer stopped at line $LINENO. Fix the problem above and run it again; finished steps are skipped."' ERR
R=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
C=$HOME/.config; L=$HOME/.local; BIN=$L/bin; STAMP=$L/share/gruvbox-terminal
OLD=$HOME/.gruvbox-terminal-backup; BACKUP=$OLD/$(date +%Y%m%d-%H%M%S)
links=no nvim=yes yes=no gone=no update=no; again=()
for a in "$@"; do case $a in
  --links) links=yes ;; --no-nvim) nvim=no ;; --yes) yes=yes ;; --uninstall) gone=yes ;; --update) update=yes ;;
  *) sed -n '2,9p' "$0"; exit 1 ;;
esac; [ "$a" = --update ] || again+=("$a"); done
say() { printf '\n\033[1;33m==> %s\033[0m\n' "$*"; }
ask() { [ $yes = yes ] && return 0; [ -t 0 ] || return 1; read -rp "$1 [y/N] " r; [[ $r == [yY]* ]]; }
[ "$(id -u)" != 0 ] || { echo "Run this as your normal user, not as root."; exit 1; }

if [ $update = yes ]; then # another look (terminal-look) and another bar change files of this folder: take them back for a moment
  look=$(cat "$R/config/tmux/look.txt" 2>/dev/null || echo gruvbox)
  "$R/bin/terminal-look" gruvbox --quiet
  git -C "$R" pull --ff-only --autostash || { "$R/bin/terminal-look" "$look" --quiet; exit 1; }
  "$R/bin/terminal-look" "$look" --quiet
  exec "$R/install.sh" "${again[@]}"
fi

ours=(tmux yazi lazygit fastfetch kitty/kitty.conf starship.toml)
for f in "$R"/config/fish/conf.d/*.fish; do ours+=("fish/conf.d/${f##*/}"); done
[ $nvim = no ] || ours+=(nvim)

if [ $gone = yes ]; then
  for f in "${ours[@]}"; do
    [[ $(readlink "$C/$f" 2>/dev/null) == "$R"/* ]] || continue
    rm "$C/$f"
    b=$(ls -d "$OLD"/*/.config/"$f" 2>/dev/null | tail -1 || true)
    if [ -n "$b" ]; then mv "$b" "$C/$f"; echo "  $f: your old settings are back"; else echo "  $f: removed"; fi
  done
  [[ $(readlink "$BIN/terminal-look" 2>/dev/null) != "$R"/* ]] || rm "$BIN/terminal-look"
  b=$(ls -d "$OLD"/*/.tmux.conf 2>/dev/null | tail -1 || true)
  if [ -n "$b" ] && [ ! -e "$HOME/.tmux.conf" ]; then mv "$b" "$HOME/.tmux.conf"; echo "  ~/.tmux.conf is back"; fi
  echo; echo "The programs in ~/.local stay. If fish is your standard shell and you don't want it: chsh -s /bin/bash"
  exit 0
fi

keep() { # move something that is in the way to the backup folder
  mkdir -p "$BACKUP/$(dirname "${1#"$HOME"/}")"; mv "$1" "$BACKUP/${1#"$HOME"/}"
  echo "  kept your old ${1/#$HOME/\~} in ${BACKUP/#$HOME/\~}"
}
say "Connecting the settings"
[ ! -e "$HOME/.tmux.conf" ] || keep "$HOME/.tmux.conf" # it would win over ours
for f in "${ours[@]}"; do
  [ "$(readlink "$C/$f" 2>/dev/null)" != "$R/config/$f" ] || continue
  if [ -e "$C/$f" ] || [ -L "$C/$f" ]; then keep "$C/$f"; fi
  mkdir -p "$(dirname "$C/$f")"; ln -s "$R/config/$f" "$C/$f"
done
mkdir -p "$BIN"; ln -sf "$R/bin/terminal-look" "$BIN/terminal-look"
# btop rewrites its own settings all the time, so it gets a copy
if [ ! -e "$C/btop" ]; then cp -r "$R/config/btop" "$C/btop"; fi
echo "  they are links into $R, so keep that folder"
[ $links = no ] || exit 0

need=(git curl unzip xz-utils bzip2 fish python3 python3-pip python3-numpy python3-pil build-essential ripgrep fd-find xclip xsel xdotool fontconfig)
if [ "$(uname -m)" != x86_64 ] || ! command -v apt-get >/dev/null; then
  echo; echo "The settings are connected. The programs can only be installed for you on Ubuntu, Debian, Pop!_OS and Mint (x86_64)."
  echo "Install these yourself: kitty, tmux (3.6 or newer), neovim (0.12 or newer), $(cut -f1 "$R/downloads.tsv" | grep -vx 'kitty\|tmux\|nvim\|font' | paste -sd, | sed 's/,/, /g'),"
  echo "fish, python with numpy and pillow, ripgrep, fd, xclip, xsel, and the font FiraCode Nerd Font."
  exit 0
fi
missing=()
for p in "${need[@]}"; do dpkg -s "$p" 2>/dev/null | grep -q '^Status: install ok' || missing+=("$p"); done
if [ ${#missing[@]} -gt 0 ]; then
  say "System packages (asks for your password)"
  echo "  ${missing[*]}"; sudo apt-get update -qq || echo "  (some package lists could not be refreshed)"
  sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "${missing[@]}" >/dev/null
fi

T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$BIN" "$STAMP"
get() { # <name>: downloads the version in downloads.tsv, checks it, unpacks it into $T/<name>
  local n v u h; IFS=$'\t' read -r n v u h < <(grep "^$1"$'\t' "$R/downloads.tsv"); version=$v
  [ "$(cat "$STAMP/$1" 2>/dev/null)" = "$v" ] && return 1
  echo "  $1 $v"; mkdir -p "$T/$1"; curl -fsSL --retry 3 -o "$T/$1.dl" "$u"
  echo "$h  $T/$1.dl" | sha256sum -c --quiet - || { echo "Wrong checksum for $1, stopping."; exit 1; }
  case $u in *.zip) unzip -q "$T/$1.dl" -d "$T/$1" ;; *) tar xf "$T/$1.dl" -C "$T/$1" ;; esac
}
done_() { echo "$version" > "$STAMP/$1"; }
say "Programs (into ~/.local)"
for p in tmux fzf bat eza zoxide btop fastfetch lazygit yazi starship; do
  get $p || continue
  f=$(find "$T/$p" -type f -name $p -perm -u+x | head -1); [ -n "$f" ] || { echo "No $p in the download"; exit 1; }
  install -m755 "$f" "$BIN/.$p.new"; mv "$BIN/.$p.new" "$BIN/$p"
  if [ $p = yazi ]; then install -m755 "$(dirname "$f")/ya" "$BIN/ya"; fi # its helper
  done_ $p
done
if get kitty; then
  rm -rf "$L/kitty.app.new"; mv "$T/kitty" "$L/kitty.app.new"; rm -rf "$L/kitty.app"; mv "$L/kitty.app.new" "$L/kitty.app"
  ln -sf "$L/kitty.app/bin/kitty" "$L/kitty.app/bin/kitten" "$BIN/"
  mkdir -p "$L/share/applications"
  sed "s|^Icon=kitty|Icon=$L/kitty.app/share/icons/hicolor/256x256/apps/kitty.png|; s|^Exec=kitty|Exec=$BIN/kitty|; s|^TryExec=kitty|TryExec=$BIN/kitty|" \
    "$L/kitty.app/share/applications/kitty.desktop" > "$L/share/applications/kitty.desktop"
  done_ kitty
fi
have=$("$BIN/nvim" --version 2>/dev/null || nvim --version 2>/dev/null || true); have=$(sed -n '1s/^NVIM v\([0-9]*\)\.\([0-9]*\).*/\1 \2/p' <<< "$have"); read -r ma mi <<< "${have:-0 0}"
if [ "$ma" -gt 0 ] || [ "$mi" -ge 12 ]; then echo "  Neovim $ma.$mi is already here"
elif get nvim; then
  rm -rf "$L/nvim-app"; mv "$T"/nvim/nvim-linux-x86_64 "$L/nvim-app"; ln -sf "$L/nvim-app/bin/nvim" "$BIN/nvim"; done_ nvim
fi
if get font; then
  mkdir -p "$L/share/fonts/FiraCodeNerdFont"; cp "$T"/font/*.ttf "$L/share/fonts/FiraCodeNerdFont/"; fc-cache -f "$L/share/fonts"; done_ font
fi
export PATH="$BIN:$PATH"
if [ $nvim = yes ]; then
  say "Neovim plugins"
  echo "  This can take several minutes on a slow connection."
  timeout 2400 nvim --headless "+Lazy! restore" +qa > "$STAMP/nvim.log" 2>&1 || echo "  Neovim reported a problem, see ${STAMP/#$HOME/\~}/nvim.log"
  echo "  $(ls "$L/share/nvim/lazy" 2>/dev/null | wc -l) plugins"
fi
f=$(command -v fish)
if [ "$(getent passwd "$(id -un)" | cut -d: -f7)" != "$f" ] && ask "Make fish your standard shell? (this terminal needs it; bash stays installed)"; then
  sudo chsh -s "$f" "$(id -un)"
fi
say "Done. Log out and back in, then open kitty."
echo "Ctrl+b, then ? shows all shortcuts."
