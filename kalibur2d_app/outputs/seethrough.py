# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The see-through window: only the avatar, with its soft edges, over whatever is behind it, and
no background colour. Windows only.

- Drag it anywhere with the left mouse button; it remembers where it was.
- "Always on top" keeps it above other windows (for an avatar on your desktop).
- Closing it (Alt+F4 while it has the focus) only switches it off, as the control window shows.
- The window itself is made with Windows' own calls (win32.py, LayeredWindow). This file is the part that
  decides when to show what, so it can be checked anywhere with a pretend window.

Capturing it: Spout2 (spout.py) is the way that keeps the see-through parts in OBS for sure. Whether OBS's
Window Capture keeps them depends on its capture method and must be tried on your PC.
"""
import numpy as np

from . import Output

TITLE = "KaliburOfKuda (see-through)"


def windows_window(on_close, on_moved, topmost):
    from .win32 import LayeredWindow
    return LayeredWindow(TITLE, on_close=on_close, on_moved=on_moved, topmost=topmost)


class SeeThroughWindow(Output):
    name = "see-through window"
    label = "See-through window"

    def __init__(self, make=windows_window, on_close=None, on_moved=None, windows=None):
        """make(on_close, on_moved, topmost) -> a window with show_frame, show, hide, move, place, set_topmost
        and destroy (win32.LayeredWindow, or a pretend one in the checks)."""
        import os
        self._make = make
        self._windows = (os.name == "nt") if windows is None else windows
        self.on_close, self.on_moved = on_close, on_moved
        self.win = None
        self.visible = False            # switched on (it shows from the next frame)
        self.topmost = True
        self.wanted_place = None        # where to put it when it first shows
        self.problem = ""               # why it cannot show, in plain words
        self.shown = 0

    @property
    def ready(self):
        return self._windows

    def open(self, place=None, topmost=True):
        """Switch it on. False (and `problem` says why) if it cannot be made."""
        if not self._windows:
            self.problem = "The see-through window needs Windows."
            return False
        self.topmost = bool(topmost)
        if place is not None:
            self.wanted_place = [int(place[0]), int(place[1])]
        if self.win is None:
            try:
                self.win = self._make(self._closed, self._moved, self.topmost)
            except Exception as e:
                self.problem = f"Windows would not make the see-through window ({type(e).__name__}: {e})."
                return False
        self.problem = ""
        self.visible = True
        self.shown = 0
        return True

    def hide(self):
        self.visible = False
        if self.win is not None:
            self.win.hide()

    def show(self, frame):
        if not self.visible or self.win is None:
            return
        self.win.show_frame(np.ascontiguousarray(frame))
        if self.shown == 0:                             # the first picture is in: now it can appear
            if self.wanted_place is not None:
                self.win.move(*self.wanted_place)
            self.win.show()
        self.shown += 1

    def set_topmost(self, on):
        self.topmost = bool(on)
        if self.win is not None:
            self.win.set_topmost(self.topmost)

    def place(self):
        if self.win is None:
            return self.wanted_place
        return self.win.place()

    def face_on_screen(self, point):
        at = self.place()
        if at is None:
            return None
        return at[0] + point[0], at[1] + point[1]

    def _closed(self):
        self.visible = False
        if self.on_close is not None:
            self.on_close()

    def _moved(self):
        if self.on_moved is not None:
            self.on_moved()

    def words(self):
        """(text, colour) for the control window."""
        if not self._windows:
            return "Needs Windows.", "soft"
        if self.problem:
            return self.problem, "bad"
        if not self.visible:
            return "Off.", "soft"
        if self.shown == 0:
            return "On: it appears with the next picture (open a rig if none is open).", "soft"
        return "On. Drag it with the left mouse button.", "good"

    def close(self):
        self.visible = False
        if self.win is not None:
            try:
                self.win.destroy()
            finally:
                self.win = None
