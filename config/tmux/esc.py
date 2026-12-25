#!/usr/bin/env python3
"""Makes Esc quit programs that only know `q` (Caps Lock is Esc on this keyboard).

  esc.py btop            Esc closes btop, or first its search box or menu
  escbin/less, pager     links to this file, so man, git log and less do it too
Everything else is passed through untouched.
"""
import fcntl, os, re, select, signal, sys, termios, tty

here = os.path.dirname(os.path.realpath(__file__))
name = os.path.basename(sys.argv[0])
if name == "esc.py":
    cmd = sys.argv[1:]
    prog = os.path.basename(cmd[0])
else:
    prog, cmd = "less", ["/usr/bin/less"] + sys.argv[1:]
is_less = prog == "less"

if not os.isatty(1):  # output goes to a file or program: no keys to translate
    os.execvp(cmd[0], cmd)
try:
    term = os.open("/dev/tty", os.O_RDWR)
except OSError:
    os.execvp(cmd[0], cmd)

saved_in = None if os.isatty(0) else os.dup(0)  # `something | less`
master, slave = os.openpty()
size = fcntl.ioctl(term, termios.TIOCGWINSZ, b"\0" * 8)
fcntl.ioctl(slave, termios.TIOCSWINSZ, size)
old = termios.tcgetattr(term)
termios.tcsetattr(slave, termios.TCSANOW, old)

pid = os.fork()
if pid == 0:
    os.setsid()
    fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    os.dup2(slave if saved_in is None else saved_in, 0)
    os.dup2(slave, 1)
    if os.isatty(2):
        os.dup2(slave, 2)
    os.closerange(3, 64)
    try:
        os.execvp(cmd[0], cmd)
    except OSError as e:
        os.write(2, f"{cmd[0]}: {e.strerror}\r\n".encode())
        os._exit(127)
os.close(slave)
if saved_in is not None:  # let `producer | less` notice when less is gone
    os.close(saved_in)
    os.dup2(term, 0)


def send(data):
    try:
        while data:
            data = data[os.write(master, data):]
    except OSError:
        pass


def resize(*_):
    fcntl.ioctl(master, termios.TIOCSWINSZ, fcntl.ioctl(term, termios.TIOCGWINSZ, b"\0" * 8))


signal.signal(signal.SIGWINCH, resize)
tty.setraw(term, termios.TCSANOW)
if is_less:  # Ctrl+C must still reach the program that feeds less
    signal.signal(signal.SIGINT, lambda *_: send(b"\x03"))
    mode = termios.tcgetattr(term)
    mode[3] |= termios.ISIG
    mode[6][termios.VSUSP] = mode[6][termios.VQUIT] = b"\0"
    termios.tcsetattr(term, termios.TCSANOW, mode)

typing = False  # in a search box or menu, where Esc should only go back one step
tail = b""
BTOP_TITLE = re.compile(rb"proc(\x1b\[22m(?:\x1b\[[\d;]*m)*)?\xe2\x94\x8c|(\x1b\[4m) ")


def has_children():
    """less can start an editor (v); Esc belongs to that editor then."""
    try:
        with open(f"/proc/{pid}/task/{pid}/children") as f:
            return bool(f.read().strip())
    except OSError:
        return False


def on_key(data):
    global typing
    if data.strip(b"\x1b") == b"" and not has_children():
        if not typing:
            return b"q"
        if is_less:
            typing = False
            return b"x\x15\x7f"  # clear the search text, then Backspace leaves the prompt
        return b"\x1b"
    if is_less:
        if typing and (b"\r" in data or b"\n" in data):
            typing = False
        elif not typing and data[:1] in (b"/", b"?", b"&") and b"\r" not in data:
            typing = True
    return data


def on_output(data):
    global typing, tail
    if prog != "btop":
        return
    tail += data
    for m in BTOP_TITLE.finditer(tail):
        # underlined cursor = search box, colourless title = a menu is open
        typing = m.group(2) is not None or m.group(1) is None
    tail = tail[-48:]


try:
    inputs = [term, master]
    while True:
        ready = select.select(inputs, [], [])[0]
        if master in ready:
            try:
                data = os.read(master, 65536)
            except OSError:
                break
            if not data:
                break
            on_output(data)
            while data:
                data = data[os.write(1, data):]
        if term in ready:
            data = os.read(term, 4096)
            if not data:
                break
            if data == b"\x1b" and select.select([term], [], [], 0.025)[0]:
                data += os.read(term, 4096)  # it was the start of an arrow key
            send(on_key(data))
finally:
    termios.tcsetattr(term, termios.TCSADRAIN, old)
    os.close(master)
_, status = os.waitpid(pid, 0)
sys.exit(os.waitstatus_to_exitcode(status) if os.WIFEXITED(status) else 0)
