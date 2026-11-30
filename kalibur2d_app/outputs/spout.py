# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Spout2: the avatar's pictures handed straight to OBS (with its free Spout2 plugin) or any other Spout2
program, see-through parts and all, through the graphics card. Windows only (Spout2 is).

How:
- The SpoutGL package (BSD licence; it wraps the free Spout SDK, BSD) does the sending. Its sendImage takes the
  picture from memory, so nothing else is needed. If SpoutGL is missing, everything else works and the control
  window says how to add it.
- Spout2 sends through OpenGL, and an OpenGL context belongs to one thread. So the sender has a thread of its
  own, which makes a hidden OpenGL window first (win32.py, HiddenGL) and does every Spout2 call itself.
- The window thread only copies the newest picture into a slot (show) and moves on; the sender sends whatever
  is newest. If it falls behind, it skips pictures rather than lagging.
- Needs nothing but Python to import (numpy is used once pictures come).
- Edges: the engine's pictures are premultiplied (kalibur2d/frames.py). That is what is sent by default: in OBS,
  set the Spout2 Capture source's "Composite mode" to "Premultiplied Alpha". "Straight" sends the colours
  divided back out by alpha, for programs that expect that (our own sums: straight_from_premultiplied).
"""
import importlib.util
import threading
import time

from . import Output

DEFAULT_NAME = "KaliburOfKuda"
GL_BGRA_EXT = 0x80E1        # the colour order of our pictures, as OpenGL numbers it (SpoutGL.enums has it too)
INSTALL = "{python} -m pip install SpoutGL"


def straight_from_premultiplied(frame, out=None):
    """Premultiplied BGRA -> straight BGRA (each colour divided back out by its alpha, rounded). Fully clear
    pixels become 0, 0, 0, 0."""
    import numpy as np
    alpha = frame[..., 3:4].astype(np.uint16)
    colour = frame[..., :3].astype(np.uint16) * 255 + (alpha >> 1)
    colour //= np.maximum(alpha, 1)
    np.minimum(colour, 255, out=colour)
    colour[np.broadcast_to(alpha == 0, colour.shape)] = 0
    if out is None:
        out = np.empty_like(frame)
    out[..., :3] = colour
    out[..., 3] = frame[..., 3]
    return out


def spoutgl_installed():
    try:
        return importlib.util.find_spec("SpoutGL") is not None
    except (ImportError, ValueError):
        return False


def load_spoutgl():
    import SpoutGL
    return SpoutGL


def windows_gl():
    from .win32 import HiddenGL
    return HiddenGL()


class Spout2(Output):
    name = "spout2"
    label = "Spout2"

    def __init__(self, name=DEFAULT_NAME, straight=False, loader=load_spoutgl, make_gl=windows_gl,
                 installed=None, windows=None, python="python"):
        import os
        self.sender_name = str(name or DEFAULT_NAME)
        self.straight = bool(straight)
        self._loader, self._make_gl = loader, make_gl
        self._installed = installed
        self._windows = (os.name == "nt") if windows is None else windows
        self.python = python
        self.visible = False                    # switched on
        self._lock = threading.Lock()
        self._slot = None                       # the newest picture, waiting to be sent
        self._fresh = threading.Event()
        self._stop = threading.Event()
        self.thread = None
        self.state = "off"                      # off, starting, sending, problem
        self.trouble = ""                       # why it is not sending, in plain words
        self.sent = 0
        self.size = (0, 0)
        self.rate = 0.0                         # pictures sent a second, lately
        self._rate_mark = (time.monotonic(), 0)

    # ---- can it work here?
    @property
    def ready(self):
        installed = spoutgl_installed() if self._installed is None else self._installed
        return self._windows and installed

    @property
    def problem(self):
        if not self._windows:
            return "Spout2 needs Windows."
        installed = spoutgl_installed() if self._installed is None else self._installed
        if not installed:
            return ("The SpoutGL package is missing in this Python, so Spout2 cannot send. To add it, in a "
                    f"Command Prompt:  {INSTALL.format(python=self.python)}")
        return ""

    # ---- on and off
    def open(self):
        """Start sending. False (and `problem` says why) if it cannot work here."""
        if not self.ready:
            return False
        self.visible = True
        if self.thread is None or not self.thread.is_alive():
            self._stop.clear()
            self.state, self.trouble, self.sent = "starting", "", 0
            self.thread = threading.Thread(target=self._run, name="KaliburOfKuda Spout2", daemon=True)
            self.thread.start()
        return True

    def hide(self, wait=2.0):
        self.visible = False
        self._stop.set()
        self._fresh.set()
        thread = self.thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(wait)
        self.thread = None
        with self._lock:
            self._slot = None
        if self.state != "problem":
            self.state = "off"

    def close(self):
        self.hide()

    def rename(self, name):
        """Send under another name from now on (restarts the sender if it is on)."""
        self.sender_name = str(name or DEFAULT_NAME)
        if self.visible:
            self.hide()
            self.open()

    def set_straight(self, on):
        self.straight = bool(on)                # read by the sender for each picture

    # ---- each picture (window thread)
    def show(self, frame):
        if not self.visible:
            return
        import numpy as np
        with self._lock:
            slot = self._slot
            if slot is None or slot.shape != frame.shape:
                slot = np.empty_like(frame)
            np.copyto(slot, frame)              # the engine reuses its picture: keep our own copy
            self._slot = slot
        self._fresh.set()

    # ---- the sender's thread
    def _run(self):
        gl = sender = None
        spare = None
        try:
            gl = self._make_gl()
            spout = self._loader()
            sender = spout.SpoutSender()
            sender.setSenderName(self.sender_name)
            self.state = "sending"
            failures = 0
            while not self._stop.is_set():
                if not self._fresh.wait(0.5):
                    continue
                self._fresh.clear()
                with self._lock:
                    frame, self._slot = self._slot, spare          # take the newest, give back the old buffer
                if frame is None or self._stop.is_set():
                    continue
                h, w = frame.shape[:2]
                picture = straight_from_premultiplied(frame) if self.straight else frame
                if sender.sendImage(picture, w, h, GL_BGRA_EXT, False, 0):
                    failures = 0
                    self.sent += 1
                    self.size = (w, h)
                    if self.state != "sending":
                        self.state, self.trouble = "sending", ""
                else:
                    failures += 1
                    if failures >= 30:
                        self.state = "problem"
                        self.trouble = "Spout2 is not taking the pictures (the graphics driver may not allow it)."
                spare = frame
                self._count()
        except Exception as e:
            self.state = "problem"
            self.trouble = f"Spout2 could not start ({type(e).__name__}: {e})."
        finally:
            if sender is not None:
                try:
                    sender.releaseSender()
                except Exception:
                    pass
            if gl is not None:
                try:
                    gl.close()
                except Exception:
                    pass

    def _count(self):
        now = time.monotonic()
        then, count = self._rate_mark
        if now - then >= 1.0:
            self.rate = (self.sent - count) / (now - then)
            self._rate_mark = (now, self.sent)

    # ---- words for the control window: (text, colour)
    def words(self):
        if not self.ready:
            return self.problem, ("soft" if not self._windows else "warn")
        if self.state == "problem":
            return self.trouble, "bad"
        if not self.visible:
            return "Off.", "soft"
        if self.state == "starting" or self.sent == 0:
            return f"Starting \"{self.sender_name}\" (it sends once a rig is open)...", "soft"
        w, h = self.size
        return (f"Sending \"{self.sender_name}\": {w} x {h}, {self.rate:.0f} pictures a second.", "good")
