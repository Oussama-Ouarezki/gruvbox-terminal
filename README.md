# gruvbox-terminal

My terminal in Gruvbox colours: kitty, tmux, fish, Starship, Neovim and Yazi, set up to work together, with one installer.

New tabs open with a moving ASCII picture. These are two of five; the others are a lake, a snowy mountain and a developer's room.

![A small boat at night, two people fish by the light of a lantern](screenshots/boat.gif)

![The blue sea: a sun with fire inside, then the moon, both mirrored in the water](screenshots/sea.gif)

![The welcome card in a new tab](screenshots/welcome.jpg)

## What you need

| | |
|---|---|
| System | **Ubuntu, Debian, Pop!_OS or Mint** on a normal PC (x86_64). I use it on Pop!_OS 22.04; the installer is tested on fresh Ubuntu 22.04 and 24.04 |
| Rights | your password for `sudo`, for the system packages |
| Internet | about 500 MB to download |
| Before you start | only `git`: `sudo apt install git` |

Everything else comes with the installer: kitty, tmux, fish, Starship, Neovim with its plugins, Yazi, fzf, bat, eza, zoxide, btop, fastfetch, lazygit, the font FiraCode Nerd Font, and Python with numpy and Pillow for the pictures.

## Install

```bash
git clone https://github.com/Oussama-Ouarezki/gruvbox-terminal ~/.gruvbox-terminal
~/.gruvbox-terminal/install.sh
```

1. Type your password when it asks for it.
2. Say **yes** when it asks whether fish should become your standard shell: this terminal needs it.
3. **Log out and back in**, then open **kitty**.
4. Press `Ctrl+b`, then `?` to see all shortcuts.

On a slow connection the Neovim plugins take a while; if they don't finish, run it again and it goes on from there.

- Settings you already have are **moved to `~/.gruvbox-terminal-backup`**, not deleted. Your `config.fish` stays as it is.
- The programs go into `~/.local`, in fixed versions with checksums ([downloads.tsv](downloads.tsv)).
- Keep the folder `~/.gruvbox-terminal`: your settings are links into it.

| Command | What it does |
|---|---|
| `install.sh --no-nvim` | keeps your own Neovim settings (the file tree on `\` needs mine) |
| `install.sh --links` | connects the settings only, installs no programs |
| `install.sh --update` | gets the newest version; your look and your bar stay |
| `install.sh --uninstall` | takes the settings away and puts your old ones back |

On another Linux or on a Mac the installer only connects the settings and lists the programs to install yourself. I haven't tested that.

## What's in it

**Sessions**, `Ctrl+Shift+T`: see every terminal live, jump to it, merge two of them (`m`), undo it (`u`). Closing a window only hides it, so your work is still there tomorrow.

![Session manager with a live view](screenshots/sessions.jpg)

**Cheatsheet**, `Ctrl+b ?`: type what you want to do. `→` and `Enter` put a star on your favorites.

![Searchable cheatsheet](screenshots/cheatsheet.jpg)

**Splits**, `Ctrl+b s`, and `Ctrl+h j k l` to move, the same keys as in Neovim

![Splits](screenshots/splits.jpg)

| Keys | |
|---|---|
| `Ctrl+t` | new tab |
| `Ctrl+\` | floating terminal, keeps running while it's hidden |
| `Ctrl+b F` | new folder, and go into it |
| `Ctrl+b f` | recent projects |
| `Ctrl+b y` | Yazi, the file manager |
| `Ctrl+b g` | lazygit |
| `Ctrl+b i` | what Claude Code changed in this folder: every file, green for new lines, red for removed ones |
| `Ctrl+b A` | choose the moving pictures and their time |
| `Ctrl+b Y` | another look for the bar: rounded, slanted, arrows, tall |
| `Ctrl+b Space` | a menu with everything |
| `Ctrl+Shift+Q` | close this terminal for good |
| `Esc` | Vim keys on the command line; `i` goes back to typing (`set -Ux NO_VIM 1` turns it off) |

`clear` and `Ctrl+l` empty the terminal, but the picture stays on top.

## Another look

![The violet and the red look: thin lines and a floating sign made of ASCII](screenshots/looks.jpg)

```
terminal-look violet     simple: thin lines, one accent colour, and a floating ASCII sign instead of the picture. Also: red, blue
terminal-look gruvbox    back
```

Or choose it in `Ctrl+b A`. The terminal, Neovim, tmux, Yazi and btop change together.

## The pictures

They follow the time of day, and the weather changes every minute and a half. By themselves they take turns every three minutes.

**`Ctrl+b A` opens the menu**: choose which pictures take turns and how long each one stays (`45s`, `2m`, `1h`, `never`).

![The menu for the pictures](screenshots/pictures.jpg)

Or type it, for ten minutes:

```
lake boat                a place: lake, mountain, room, boat or sea
lake mountain snow 22    a place, a weather and an hour
lake auto                back to normal
```

Weather: `clear` `clouds` `wind` `rain` `storm` `rainbow` `snow` `fog` `aurora` `stars` `fireflies`

They only move while you look at them, but then they need about half to one processor core. `set -Ux NO_ANIM 1` shows plain text instead.
They move only in kitty; other terminals get a still picture.

## Your own settings

An update never touches these: `~/.config/kitty/local.conf` (read last, for example `font_size 14`) and your own `~/.config/fish/config.fish`.

## Thanks to

[Gruvbox](https://github.com/morhetz/gruvbox), [Catppuccin for tmux](https://github.com/catppuccin/tmux) and [tmux-power](https://github.com/wfxr/tmux-power) for the shapes of the bar, [tmux-gruvbox](https://github.com/egel/tmux-gruvbox) (GPL-3), [kickstart.nvim](https://github.com/nvim-lua/kickstart.nvim), and the [Starship Gruvbox Rainbow preset](https://starship.rs/presets/gruvbox-rainbow). Their licenses are in their folders.

My own parts are under the MIT license. Built with help from Claude Code.
