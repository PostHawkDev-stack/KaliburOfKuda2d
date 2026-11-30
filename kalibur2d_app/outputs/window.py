# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The output window: the avatar on a solid colour, nothing else, for capturing.

In OBS: add a Window Capture source, pick "KaliburOfKuda output", then add a Chroma Key filter (green by
default; pick the same colour as the window's background). The window is exactly the avatar's size; its
title bar is not part of the picture (OBS's "Client area" is on by default).

Closing this window only hides it (the control window can show it again); closing the control window ends the
program.
"""
import re
import tkinter as tk

from kalibur2d.frames import over_colour, parse_colour

from ..display import PictureMaker
from . import Output

TITLE = "KaliburOfKuda output"
_GEOMETRY = re.compile(r"^(\d+)x(\d+)\+?(-?\d+)\+?(-?\d+)$")


class OutputWindow(Output):
    name = "window"
    label = "Output window"

    def __init__(self, root, background="#00FF00", place=None, on_close=None):
        self.top = tk.Toplevel(root, bg=background)
        self.top.title(TITLE)
        self.top.resizable(False, False)
        self.top.protocol("WM_DELETE_WINDOW", self._closed)
        self.on_close = on_close
        self.canvas = tk.Canvas(self.top, width=360, height=360, bg=background, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.maker = PictureMaker(tk, self.top)
        self.size = (360, 360)
        self.photo = None
        self.item = None
        self.background = background
        self._bgr = parse_colour(background)
        self.visible = True
        if place is not None:
            self.top.geometry(f"+{int(place[0])}+{int(place[1])}")

    # ---- showing
    def show(self, frame):
        h, w = frame.shape[:2]
        if (w, h) != self.size:
            self.size = (w, h)
            self.canvas.configure(width=w, height=h)
        photo = self.maker.picture(over_colour(frame, self._bgr, rgb=True))
        if self.item is None:
            self.item = self.canvas.create_image(0, 0, anchor="nw", image=photo)
        else:
            self.canvas.itemconfigure(self.item, image=photo)
        self.photo = photo                      # keep it, or Tk forgets the picture; the old one goes now

    def clear(self):
        if self.item is not None:
            self.canvas.delete(self.item)
            self.item = None
        self.photo = None

    def set_background(self, colour):
        self._bgr = parse_colour(colour)
        self.background = colour
        self.top.configure(bg=colour)
        self.canvas.configure(bg=colour)

    # ---- the window
    def open(self):
        self.top.deiconify()
        self.visible = True

    def hide(self):
        self.top.withdraw()
        self.visible = False

    def _closed(self):
        self.hide()
        if self.on_close is not None:
            self.on_close()

    def place(self):
        """[x, y] of the window on the screen (to put it back there next time), or None."""
        found = _GEOMETRY.match(str(self.top.geometry()))
        return [int(found.group(3)), int(found.group(4))] if found else None

    def face_on_screen(self, point):
        """A point in the avatar's picture -> where it is on the screen."""
        return self.top.winfo_rootx() + point[0], self.top.winfo_rooty() + point[1]

    def close(self):
        self.photo = None
        try:
            self.top.destroy()
        except tk.TclError:
            pass
