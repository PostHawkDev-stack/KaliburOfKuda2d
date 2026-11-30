# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The avatar looks toward the mouse pointer. Needs nothing but Python.

Where it looks comes from how far the pointer is from its face on the screen, measured against half the
screen: lean(d) = 1.6 d / sqrt(1 + (1.6 d)^2), our own soft curve. It is 0 at the face, about 0.85 half a
screen away, and never quite reaches 1, so the eyes ease toward the pointer and do not hit a wall. The
engine's springs then smooth it further.
"""
import math

from kalibur2d.dials import MOUSE

from . import Input

STRENGTH = 1.6


def lean(d):
    v = STRENGTH * float(d)
    return v / math.sqrt(1.0 + v * v)


class MouseLook(Input):
    name = "mouse"
    label = "Follows the mouse"

    def __init__(self, pointer, anchor, reach, priority=MOUSE):
        self.pointer = pointer          # () -> (x, y): the pointer on the screen
        self.anchor = anchor            # () -> (x, y) of the face on the screen, or None (not shown)
        self.reach = reach              # () -> (half the screen's width, half its height)
        self.priority = priority

    def poll(self, now, dials):
        face = self.anchor()
        if face is None:
            return
        px, py = self.pointer()
        rx, ry = self.reach()
        dials.write("look_x", lean((px - face[0]) / max(1.0, rx)), by=self.name, priority=self.priority)
        dials.write("look_y", lean((py - face[1]) / max(1.0, ry)), by=self.name, priority=self.priority)
