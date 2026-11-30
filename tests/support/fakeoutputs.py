# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Pretend Windows parts for the output checks: a see-through window (what win32.LayeredWindow does, recorded
instead of shown), a SpoutGL module whose sender keeps what it was sent, and a hidden OpenGL window. Each
records which thread used it, because Spout2's rule is one thread for everything. Needs nothing but Python
(and numpy where pictures are kept)."""
import threading


class PretendWindow:
    def __init__(self, on_close, on_moved, topmost):
        self.on_close, self.on_moved, self.topmost = on_close, on_moved, topmost
        self.frames = []
        self.at = [100, 100]
        self.shown = False
        self.destroyed = False
        self.events = []

    def show_frame(self, frame):
        assert frame.flags["C_CONTIGUOUS"], "Windows needs the rows one after another"
        self.frames.append(frame.copy())
        self.events.append("frame")

    def show(self):
        self.shown = True
        self.events.append("show")

    def hide(self):
        self.shown = False
        self.events.append("hide")

    def move(self, x, y):
        self.at = [x, y]
        self.events.append(("move", x, y))

    def place(self):
        return list(self.at)

    def set_topmost(self, on):
        self.topmost = on

    def destroy(self):
        self.destroyed = True

    # what Windows would do
    def dragged_to(self, x, y):
        self.at = [x, y]
        self.on_moved()

    def alt_f4(self):
        self.hide()
        self.on_close()


class Maker:
    """make(on_close, on_moved, topmost) for SeeThroughWindow; keeps the windows it made."""

    def __init__(self, fail=None):
        self.made = []
        self.fail = fail

    def __call__(self, on_close, on_moved, topmost):
        if self.fail is not None:
            raise self.fail
        window = PretendWindow(on_close, on_moved, topmost)
        self.made.append(window)
        return window


class PretendGL:
    def __init__(self, card):
        self.card = card
        self.thread = threading.current_thread()
        card.log.append(("gl", self.thread))

    def close(self):
        self.card.log.append(("gl closed", threading.current_thread()))


class PretendSpout:
    """Stands in for the SpoutGL module: SpoutSender() and enums."""

    GL_BGRA_EXT = 0x80E1

    def __init__(self, refuse=False):
        self.log = []                   # (what, thread)
        self.senders = []
        self.refuse = refuse            # sendImage answers False (the graphics driver does not allow it)
        self.lock = threading.Lock()

    def SpoutSender(self):
        sender = _Sender(self)
        self.senders.append(sender)
        return sender

    def make_gl(self):
        return PretendGL(self)

    def loader(self):
        self.log.append(("loaded", threading.current_thread()))
        return self


class _Sender:
    def __init__(self, card):
        self.card = card
        self.name = None
        self.sent = []                  # (copy of the picture, w, h, format, invert, fbo)
        self.released = False
        card.log.append(("sender", threading.current_thread()))

    def setSenderName(self, name):
        self.name = name

    def sendImage(self, picture, w, h, fmt, invert, fbo):
        self.card.log.append(("send", threading.current_thread()))
        if self.card.refuse:
            return False
        with self.card.lock:
            self.sent.append((picture.copy(), w, h, fmt, invert, fbo))
        return True

    def releaseSender(self):
        self.released = True
        self.card.log.append(("released", threading.current_thread()))


class PretendKeys:
    """Stands in for win32.HotkeyWindow: keeps the hotkeys asked for; `taken` lists (modifiers, key) another
    program already has. press(modifiers, key) is what Windows does when one is pressed."""

    def __init__(self, taken=()):
        self.taken = set(taken)
        self.registered = {}            # number -> (modifiers, key)
        self.destroyed = False
        self.on_press = None

    def __call__(self, on_press):      # used as Hotkeys(make=...)
        self.on_press = on_press
        self.destroyed = False
        return self

    def register(self, number, modifiers, key):
        if (modifiers & 0xF, key) in self.taken:
            return "another program already uses it"
        self.registered[number] = (modifiers, key)
        return ""

    def unregister(self, number):
        self.registered.pop(number, None)

    def press(self, modifiers, key):
        for number, (mods, k) in self.registered.items():
            if (mods & 0xF, k) == (modifiers, key):
                self.on_press(number)

    def destroy(self):
        self.registered.clear()
        self.destroyed = True
