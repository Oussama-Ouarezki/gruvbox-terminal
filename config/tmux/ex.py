#!/usr/bin/env python3
"""The `:` command line of Neovim, for terminals. Started in a small popup by act.sh.
Esc cancels, Tab completes, Up and Down go through earlier commands."""
import glob, os, pathlib, re, select, shlex, subprocess, sys, termios, tty

pane = sys.argv[1]
HERE = pathlib.Path(__file__).resolve().parent
HIST = pathlib.Path.home() / ".local/state/tmux-cmdline"


def tmux(*a):
    return subprocess.run(["tmux", *a], capture_output=True, text=True).stdout.rstrip("\n")


get = lambda f: tmux("display-message", "-p", "-t", pane, f)
act = lambda name, arg="": ["sh", str(HERE / "act.sh"), name, pane, arg]
fishq = lambda s: "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"
nvim = lambda f: "nvim" + "".join(" " + fishq(x) for x in f)


class Oops(Exception):
    pass


def split(flag):
    def f(args, bang):
        c = ["tmux", "split-window", flag, "-t", pane, "-c", get("#{pane_current_path}")]
        return c + ([shlex.join(["nvim", *args])] if args else [])
    return f


def tabnew(args, bang):
    c = ["tmux", "new-window", "-t", get("#{session_id}") + ":", "-c", get("#{pane_current_path}")]
    return c + ([shlex.join(["nvim", *args])] if args else [])


def write(args, bang):
    if not args:
        raise Oops("E32: No file name. Use :w name to save this terminal's output")
    f = pathlib.Path(get("#{pane_current_path}"), os.path.expanduser(args[0]))
    if f.exists() and not bang:
        raise Oops("E13: File exists (add ! to override)")
    text = tmux("capture-pane", "-pJ", "-S", "-", "-t", pane)
    try:
        f.write_text(text + "\n")
    except OSError as e:
        raise Oops(f"E212: Can't open file for writing: {e.strerror}")
    return say(f'"{f.name}" {len(text.splitlines())} lines written')


def quitall(args, bang):
    s = get("#{session_id}")
    if bang:
        return ["tmux", "kill-session", "-t", s]
    return ["tmux", "confirm-before", "-p", "End this session and everything running in it? (y/n)", f"kill-session -t '{s}'"]


def only(args, bang):
    return act("win", "o")


def need(args, what):
    if not args:
        raise Oops("E471: Argument required: " + what)
    return args


say = lambda t: ["tmux", "display-message", "-d", "3000", t.replace("#", "##")]
T = lambda *a: (lambda args, bang: ["tmux", *a])
sess = lambda: get("#{session_id}")
C = {}


def cmd(names, f):  # "q uit" in Vim style: first word is the shortest form
    for n in names.split():
        C[n] = f


cmd("q quit clo close bd bdelete wq x exit", lambda a, b: ["tmux", "kill-pane", "-t", pane])
cmd("qa qall quitall wqa xa", quitall)
cmd("on only", only)
cmd("vs vsp vsplit vne vnew", split("-h"))
cmd("sp split new", split("-v"))
cmd("term terminal", lambda a, b: act("run", " ".join(a)) if a else act("hterm"))
cmd("tabe tabedit tabnew", tabnew)
cmd("tabc tabclose", lambda a, b: ["tmux", "kill-window", "-t", get("#{window_id}")])
cmd("tabo tabonly", lambda a, b: ["tmux", "kill-window", "-a", "-t", get("#{window_id}")])
cmd("tabn tabnext bn bnext", lambda a, b: ["tmux", "select-window", "-t", f"{sess()}:{a[0]}"] if a else ["tmux", "next-window", "-t", sess()])
cmd("tabp tabprevious bp bprevious", lambda a, b: ["tmux", "previous-window", "-t", sess()])
cmd("b buffer", lambda a, b: ["tmux", "select-window", "-t", f"{sess()}:{need(a, 'tab number')[0]}"])
cmd("ls buffers files tabs", lambda a, b: act("terms"))
cmd("e edit", lambda a, b: act("run", nvim(a)))
cmd("w write", write)
cmd("cd", lambda a, b: act("run", "cd -") if a == ["-"] else act("goto", os.path.join(get("#{pane_current_path}"), a[0] if a else str(pathlib.Path.home()))))
cmd("pwd", lambda a, b: say(get("#{pane_current_path}")))
cmd("h help", lambda a, b: act("run", "man " + shlex.join(a)) if a else act("keys", "vim"))
cmd("Man", lambda a, b: act("run", "man " + shlex.join(need(a, "page"))))
cmd("so source", T("source-file", str(pathlib.Path.home() / ".config/tmux/tmux.conf"), ";", "display-message", "Config reloaded"))
cmd("mes messages", T("show-messages"))
cmd("noh nohlsearch", lambda a, b: None)
cmd("file f", lambda a, b: ["tmux", "rename-window", "-t", get("#{window_id}"), " ".join(need(a, "name"))])
cmd("LazyGit", lambda a, b: act("lazygit"))
cmd("projects", lambda a, b: act("projects"))
cmd("Neotree", lambda a, b: act("tree"))
cmd("Telescope", lambda a, b: act({"live_grep": "grep", "oldfiles": "recent", "buffers": "terms", "keymaps": "keys",
                                   "help_tags": "man", "projects": "projects"}.get(a[0] if a else "", "files")))
SHOW = ["quit", "qall", "only", "vsplit", "split", "terminal", "tabedit", "tabnew", "tabclose", "tabonly", "tabnext", "tabprevious",
        "buffer", "buffers", "edit", "write", "cd", "pwd", "help", "Man", "source", "messages", "file", "projects", "LazyGit", "Neotree", "Telescope"]
PICK = ["find_files", "live_grep", "oldfiles", "buffers", "keymaps", "help_tags", "projects"]


def parse(line):
    line = line.strip().lstrip(":").strip()
    if not line:
        return None
    if line.isdigit():
        return act("line", line)
    if line == "$":
        return ["tmux", "copy-mode", "-t", pane, ";", "send-keys", "-t", pane, "-X", "history-bottom"]
    if line[0] == "!":
        return act("run", line[1:].strip())
    m = re.match(r"([A-Za-z]+)(!?)\s*(.*)$", line)
    if not m or m[1] not in C:
        raise Oops("E492: Not an editor command: " + line)
    try:
        args = [os.path.expanduser(x) for x in shlex.split(m[3])]
    except ValueError:
        raise Oops("E115: Missing quote: " + m[3])
    return C[m[1]](args, bool(m[2]))


def complete(text):
    head, sep, last = text.rpartition(" ")
    if not sep:
        return [c for c in SHOW if c.startswith(text)]
    if head.split()[0] == "Telescope":
        return [head + " " + p for p in PICK if p.startswith(last)]
    base = os.path.expanduser(last)
    out = []
    for p in sorted(glob.glob(glob.escape(os.path.join(get("#{pane_current_path}"), base)) + "*")):
        tail = os.path.basename(p) + ("/" if os.path.isdir(p) else "")
        out.append(head + " " + (last[: last.rfind("/") + 1] + tail).replace(" ", "\\ "))
    return out


def edit():
    try:
        hist = HIST.read_text().splitlines()
    except OSError:
        hist = []
    text, cur, at, options, idx = "", 0, len(hist), [], -1
    w = sys.stdout.write
    w("\033[5 q")
    while True:
        cols = os.get_terminal_size().columns
        known = re.match(r"[A-Za-z]+", text)
        colour = "38;2;184;187;38" if known and known[0] in C else "38;2;235;219;178"
        first, rest = (known[0], text[known.end():]) if known else ("", text)
        hint = f"  {idx + 1}/{len(options)}" if len(options) > 1 else ""
        over = max(0, len(text) + 5 + len(hint) - cols)
        shown = f"\033[1;{colour}m{first}\033[0;38;2;235;219;178m{rest}" if not over else text[over:]
        w(f"\r\033[K\033[38;2;250;189;47m : \033[0m{shown}\033[38;2;124;111;100m{hint}\033[0m\r\033[{3 + cur - over}C")
        sys.stdout.flush()
        data = os.read(0, 1024).decode("utf-8", "ignore")
        if data == "\x1b" and select.select([0], [], [], 0.025)[0]:
            data += os.read(0, 1024).decode("utf-8", "ignore")
        for k in re.findall(r"\x1b\[[\d;]*[A-Za-z~]|\x1b.|\x1b|[^\x1b]", data):
            if k not in ("\t", "\x1b[Z"):
                options, idx = [], -1
            if k in ("\x1b", "\x03") or (k in ("\x7f", "\b") and not text):
                return None
            elif k in "\r\n":
                if text.strip():
                    HIST.parent.mkdir(parents=True, exist_ok=True)
                    HIST.write_text("\n".join(([h for h in hist if h != text] + [text])[-200:]) + "\n")
                return text
            elif k in ("\x7f", "\b"):
                if cur:
                    text, cur = text[: cur - 1] + text[cur:], cur - 1
            elif k in ("\x17", "\x1b[127;5u"):
                left = re.sub(r"\S+\s*$", "", text[:cur])
                text, cur = left + text[cur:], len(left)
            elif k == "\x15":
                text, cur = text[cur:], 0
            elif k in ("\t", "\x1b[Z"):
                if not options:
                    options = complete(text)
                if options:
                    idx = (idx + (1 if k == "\t" else -1)) % len(options)
                    text = options[idx]
                    cur = len(text)
            elif k in ("\x1b[A", "\x1b[B", "\x10", "\x0e"):
                at = min(len(hist), max(0, at + (-1 if k in ("\x1b[A", "\x10") else 1)))
                text = hist[at] if at < len(hist) else ""
                cur = len(text)
            elif k == "\x1b[D":
                cur = max(0, cur - 1)
            elif k == "\x1b[C":
                cur = min(len(text), cur + 1)
            elif k in ("\x1b[H", "\x02"):
                cur = 0
            elif k in ("\x1b[F", "\x05"):
                cur = len(text)
            elif len(k) == 1 and k.isprintable():
                text, cur = text[:cur] + k + text[cur:], cur + 1


old = termios.tcgetattr(0)
try:
    tty.setraw(0, termios.TCSANOW)  # keep keys typed before we were ready
    line = edit()
finally:
    termios.tcsetattr(0, termios.TCSADRAIN, old)
if line:
    try:
        do = parse(line)
    except Oops as e:
        do = say(str(e))
    if do:  # tmux runs it just after this popup has closed
        tmux("run-shell", "-b", "-d", "0.05", shlex.join(do).replace("#", "##") + " >/dev/null 2>&1 || true")
