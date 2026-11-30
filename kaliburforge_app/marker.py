# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The marking window: her drawing, zoomed in as far as you like, to draw a box round her eyes, mouth and ears.

For the times the finder gets a part wrong and three presses are not fine enough. Choose a part, drag a box
round it; a box drawn again takes the place of the one before. The wheel zooms in and out where the pointer is,
and dragging with the right button moves the picture about. Boxes are kept in her drawing's own pixels, so
zooming never moves them.

    View     the sums: which piece of her drawing is on show, and how big (no window needed)
    Marker   the window
"""
import tkinter as tk

import cv2
import numpy as np

from kalibur2d_app.display import PictureMaker
from kalibur2d_app.theme import BG, FG, SOFT, Choice, FlatButton, row, words

SHOWN = (640, 660)              # the picture's place in the window, in pixels
STEP = 1.5                      # one notch of the wheel, or one press of a zoom button
MOST = 12.0                     # the closest: this many pixels on screen for one of her drawing's
PARTS = (("Left eye", "eye_l"), ("Right eye", "eye_r"), ("Left iris", "iris_l"), ("Right iris", "iris_r"),
         ("Mouth", "mouth"), ("Left ear", "ear_l"), ("Right ear", "ear_r"))
COLOURS = {"eye_l": (255, 160, 0), "eye_r": (255, 80, 200), "iris_l": (255, 255, 0), "iris_r": (200, 255, 120),
           "mouth": (0, 200, 0), "ear_l": (0, 170, 255), "ear_r": (0, 90, 255)}         # blue, green, red
SHORT = {"eye_l": "L eye", "eye_r": "R eye", "iris_l": "L iris", "iris_r": "R iris", "mouth": "mouth",
         "ear_l": "L ear", "ear_r": "R ear"}
HOW = ("Choose a part, then drag a box round it on the picture. Left and right mean the left and right of the "
       "picture. An EYE is the whole eye, from the top of her lash to her lower lid; an IRIS is the coloured "
       "round inside it, and is used just as you draw it. Wheel: zoom in and out. Drag with the right button: "
       "move the picture. Her eyes go together, and so do her ears; parts you draw no box for are found the "
       "usual way.")


class View:
    """Which piece of a picture is on show. size: the picture's (width, height). shown: the place it is shown
    in. zoom: screen pixels for one picture pixel. at: the picture pixel in the place's top left corner."""

    def __init__(self, size, shown=SHOWN):
        self.size, self.shown = (int(size[0]), int(size[1])), (int(shown[0]), int(shown[1]))
        self.fit = min(self.shown[0] / self.size[0], self.shown[1] / self.size[1])
        self.zoom, self.at = self.fit, (0.0, 0.0)
        self.whole()

    def whole(self):
        """All of the picture, in the middle of its place."""
        self.zoom = self.fit
        self._hold((0.0, 0.0))

    def _hold(self, at):
        """Keep the picture from sliding out of its place; smaller than its place, it sits in the middle."""
        held = []
        for i in (0, 1):
            seen = self.shown[i] / self.zoom                # how many picture pixels fit across
            spare = self.size[i] - seen
            held.append(spare / 2 if spare <= 0 else min(max(at[i], 0.0), spare))
        self.at = (held[0], held[1])

    def to_picture(self, x, y):
        """The place in the picture under a place on screen."""
        return self.at[0] + x / self.zoom, self.at[1] + y / self.zoom

    def to_screen(self, x, y):
        return (x - self.at[0]) * self.zoom, (y - self.at[1]) * self.zoom

    def zoom_by(self, times, x=None, y=None):
        """Zoom in (times above 1) or out, keeping what is under the screen place (x, y) where it is."""
        x = self.shown[0] / 2 if x is None else x
        y = self.shown[1] / 2 if y is None else y
        px, py = self.to_picture(x, y)
        self.zoom = min(max(self.zoom * times, self.fit), max(MOST, self.fit))
        self._hold((px - x / self.zoom, py - y / self.zoom))

    def move_by(self, dx, dy):
        """Slide the picture by this many screen pixels."""
        self._hold((self.at[0] - dx / self.zoom, self.at[1] - dy / self.zoom))

    def piece(self, picture, boxes=None, live=None, faint=()):
        """What is on show, as a picture the size of its place (same channels order as given), with the boxes
        drawn on it. boxes: {name: (x0, y0, x1, y1)} in the picture's pixels. live: (name, box) being drawn.
        faint: the names of boxes drawn thinly (what the finder saw, not yet anyone's own)."""
        w, h = self.shown
        # the picture pixels under each screen pixel
        xs = np.floor(self.at[0] + (np.arange(w) + 0.5) / self.zoom).astype(np.int64)
        ys = np.floor(self.at[1] + (np.arange(h) + 0.5) / self.zoom).astype(np.int64)
        inside_x, inside_y = (xs >= 0) & (xs < self.size[0]), (ys >= 0) & (ys < self.size[1])
        out = np.full((h, w, 3), 40, np.uint8)
        if self.zoom >= 1.0:                                # zoomed in: each of her pixels a clean square
            got = picture[np.clip(ys, 0, self.size[1] - 1)][:, np.clip(xs, 0, self.size[0] - 1)]
        else:                                               # zoomed out: shrunk smoothly
            small = cv2.resize(picture, (max(int(round(self.size[0] * self.zoom)), 1),
                                         max(int(round(self.size[1] * self.zoom)), 1)), interpolation=cv2.INTER_AREA)
            sx = np.clip(np.floor((xs + 0.5) * self.zoom).astype(np.int64), 0, small.shape[1] - 1)
            sy = np.clip(np.floor((ys + 0.5) * self.zoom).astype(np.int64), 0, small.shape[0] - 1)
            got = small[sy][:, sx]
        keep = inside_y[:, None] & inside_x[None, :]
        out[keep] = got[..., :3][keep]
        every = dict(boxes or {})
        if live is not None:
            every[live[0]] = live[1]
        for name, box in every.items():
            if box is None:
                continue
            (x0, y0), (x1, y1) = self.to_screen(box[0], box[1]), self.to_screen(box[2], box[3])
            p0, p1 = (int(round(min(x0, x1))), int(round(min(y0, y1)))), (int(round(max(x0, x1))), int(round(max(y0, y1))))
            colour = COLOURS.get(name, (255, 255, 255))
            if name in faint and not (live is not None and live[0] == name):
                cv2.rectangle(out, p0, p1, colour, 1)
            else:
                cv2.rectangle(out, p0, p1, (0, 0, 0), 4)
                cv2.rectangle(out, p0, p1, colour, 2)
            label = (p0[0] + 2, p0[1] - 6 if p0[1] > 18 else p1[1] + 16)
            cv2.putText(out, SHORT.get(name, name), label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
            cv2.putText(out, SHORT.get(name, name), label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, 1, cv2.LINE_AA)
        return out


class Marker:
    """The window. picture: her drawing (BGR or BGRA). boxes: the boxes to begin with ({name: box}, any of
    PARTS). own: the names among them that she drew herself before; the rest are what the finder saw, shown
    thinly, and are only sent back if she draws them again (or to make a pair with one she drew).
    done(boxes): called with her own boxes when "Make her rig with these boxes" is pressed."""

    def __init__(self, parent, theme, picture, boxes, done, name="her", own=()):
        self.picture = np.ascontiguousarray(picture[..., :3])
        self.done = done
        self.boxes = {k: [float(v) for v in box] for k, box in (boxes or {}).items() if k in COLOURS and box}
        self.mine = {k for k in own if k in self.boxes}
        self.part = "eye_l"
        self.view = View((self.picture.shape[1], self.picture.shape[0]))
        self._from = None               # where a box's drag began, in the picture's pixels
        self._live = None               # the box being dragged out
        self._grip = None               # where a move of the picture began, on screen
        self._photo = None
        self.closed = False
        self.top = tk.Toplevel(parent, bg=BG)
        self.top.title(f"Mark {name} by hand")
        self.top.resizable(False, False)
        self.top.protocol("WM_DELETE_WINDOW", self.close)
        self.maker = PictureMaker(tk, self.top)
        t = theme
        body = tk.Frame(self.top, bg=BG)
        body.pack(padx=10, pady=8)
        words(body, t, HOW, FG, wrap=SHOWN[0])
        r = row(body)
        self.parts = Choice(r, t, PARTS, self.part, self.choose)
        self.parts.pack(side="left")
        r = row(body)
        FlatButton(r, t, "Zoom in", lambda: self.zoom(STEP), small=True).pack(side="left")
        FlatButton(r, t, "Zoom out", lambda: self.zoom(1 / STEP), small=True).pack(side="left", padx=(4, 0))
        FlatButton(r, t, "Whole picture", self.whole, small=True).pack(side="left", padx=(4, 0))
        self.clear_button = FlatButton(r, t, "Clear this box", self.clear, small=True)
        self.clear_button.pack(side="left", padx=(16, 0))
        self.zoom_words = tk.Label(r, text="", font=t.small, bg=BG, fg=SOFT)
        self.zoom_words.pack(side="left", padx=(10, 0))
        self.shown = tk.Label(body, bg=BG, bd=0, padx=0, pady=0, highlightthickness=0, cursor="crosshair")
        self.shown.pack(pady=6)
        self.shown.bind("<Button-1>", self._begin)
        self.shown.bind("<B1-Motion>", self._drag)
        self.shown.bind("<ButtonRelease-1>", self._end)
        self.shown.bind("<Button-3>", self._grab)
        self.shown.bind("<B3-Motion>", self._slide)
        self.shown.bind("<MouseWheel>", self._wheel)                    # Windows and macOS
        self.shown.bind("<Button-4>", lambda e: self.zoom(STEP, e.x, e.y))          # the wheel elsewhere
        self.shown.bind("<Button-5>", lambda e: self.zoom(1 / STEP, e.x, e.y))
        self.said = words(body, t, "", SOFT, wrap=SHOWN[0])
        r = row(body)
        self.go_button = FlatButton(r, t, "Make her rig with these boxes", self.finish)
        self.go_button.pack(side="left")
        FlatButton(r, t, "Never mind", self.close, small=True).pack(side="left", padx=(8, 0))
        self.draw()

    # ---- what the buttons do
    def choose(self, part):
        self.part = part
        self.draw()

    def clear(self):
        self.boxes.pop(self.part, None)
        self.mine.discard(self.part)
        self.draw()

    def zoom(self, times, x=None, y=None):
        self.view.zoom_by(times, x, y)
        self.draw()

    def whole(self):
        self.view.whole()
        self.draw()

    def finish(self):
        if not self.mine:
            self.said.configure(text="No box of your own has been drawn yet, so there is nothing to change.")
            return
        send = set(self.mine)
        for a, b in (("eye_l", "eye_r"), ("ear_l", "ear_r")):           # one of a pair: the finder's makes the pair
            for one, other in ((a, b), (b, a)):
                if one in send and other not in send and other in self.boxes:
                    send.add(other)
        boxes = {k: [int(round(v)) for v in self.boxes[k]] for k in send}
        self.close()
        self.done(boxes)

    def close(self):
        if not self.closed:
            self.closed = True
            self.top.destroy()

    # ---- the mouse
    def _wheel(self, event):
        self.zoom(STEP if event.delta > 0 else 1 / STEP, event.x, event.y)

    def _begin(self, event):
        self._from = self.view.to_picture(event.x, event.y)
        self._live = None

    def _drag(self, event):
        if self._from is None:
            return
        x, y = self.view.to_picture(event.x, event.y)
        self._live = self._boxed(self._from, (x, y))
        self.draw()

    def _end(self, event):
        if self._from is None:
            return
        box = self._boxed(self._from, self.view.to_picture(event.x, event.y))
        self._from, self._live = None, None
        if box[2] - box[0] >= 4 and box[3] - box[1] >= 3:   # a press without a drag changes nothing
            self.boxes[self.part] = box
            self.mine.add(self.part)
        self.draw()

    def _boxed(self, a, b):
        w, h = self.view.size
        xs, ys = sorted((min(max(a[0], 0), w), min(max(b[0], 0), w))), sorted((min(max(a[1], 0), h), min(max(b[1], 0), h)))
        return [xs[0], ys[0], xs[1], ys[1]]

    def _grab(self, event):
        self._grip = (event.x, event.y)

    def _slide(self, event):
        if self._grip is None:
            return
        self.view.move_by(event.x - self._grip[0], event.y - self._grip[1])
        self._grip = (event.x, event.y)
        self.draw()

    # ---- the picture
    def draw(self):
        if self.closed:
            return
        live = (self.part, self._live) if self._live is not None else None
        piece = self.view.piece(self.picture, self.boxes, live, faint=set(self.boxes) - self.mine)
        self._photo = self.maker.picture(piece[..., ::-1])              # kept, or Tk lets go of it
        self.shown.configure(image=self._photo)
        self.zoom_words.configure(text=f"{self.view.zoom / self.view.fit:.1f} times the whole picture")
        have = [label for label, part in PARTS if part in self.mine]
        self.said.configure(text=("Your boxes (thick): " + ", ".join(have) + ". " if have else "No box of your own yet. ")
                            + "Thin boxes are what the finder saw; they are left to the finder unless you draw them again.")
