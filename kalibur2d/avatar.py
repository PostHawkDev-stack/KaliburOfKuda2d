# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The avatar: one rig ready to draw, and the dials that drive it.

This is what programs use (KaliburOfKuda's own, and any other). Each picture:

    1. whatever drives the avatar writes its dials (avatar.dials.write(...));
    2. avatar.update(dt) reads the dials and moves the engine on (long gaps are cut into short steps, so the
       motion looks the same at any picture rate);
    3. avatar.render() gives the picture (see frames.py).

KaliburOfKuda 2D opens Rig2D rigs (rig.py), which KaliburForge makes. The avatar's own bookkeeping needs nothing
but Python; Avatar.open() (reading the rig and its sheet of pictures) needs numpy and OpenCV.
"""
from .dials import Dial, DialBoard

# The dials every avatar has; the engine adds its own (the head's turn, the brows, the smile, the lids).
STANDARD_DIALS = (
    Dial("look_x", -1.0, 0.0, 1.0, "where it looks: left (-1) to right (1)"),
    Dial("look_y", -1.0, 0.0, 1.0, "where it looks: up (-1) to down (1)"),
    Dial("voice", 0.0, 0.0, 1.0, "how loud its voice is, 0 to 1: opens the mouth while it speaks"),
    Dial("speaking", 0.0, 0.0, 1.0, "1 while it speaks"),
    Dial("thinking", 0.0, 0.0, 1.0, "1 while it thinks: a head tilt, eyes up and aside"),
    Dial("liveliness", 0.0, 1.0, 3.0, "how much it moves: 0 still (blinks and the mouth only), 1 as made"),
    Dial("vowel_open", 0.0, 1.0, 1.0, "how open the voice's vowel is: 1 as in \"a\", 0.55 as in \"e\" and \"o\", "
         "0.15 as in \"i\" and \"u\" (at rest 1: the mouth opens with loudness alone)"),
    Dial("vowel_wide", -1.0, 0.0, 1.0, "how the voice's vowel shapes the lips: 1 spread (as in \"i\"), 0 relaxed "
         "(as in \"a\"), -1 rounded (as in \"u\")"),
)
STANDARD_NAMES = frozenset(d.name for d in STANDARD_DIALS)
STEP = 1 / 30           # the engine moves on in steps no longer than this (seconds)
LONGEST = 0.5           # a longer gap (the computer was busy) counts as this much


class RigInfo:
    """What a rig is, in words for people."""

    __slots__ = ("name", "folder", "format", "picture", "parts", "notes", "credits")

    def __init__(self, name, folder, picture, parts, notes=(), credits=(), format="Rig2D"):
        self.name, self.folder, self.format = str(name), str(folder), str(format)
        self.picture, self.parts, self.notes = tuple(picture), int(parts), list(notes)
        self.credits = list(credits)

    def describe(self):
        w, h = self.picture
        parts = f"{self.parts} part" + ("" if self.parts == 1 else "s")
        return f"{self.name}: a {self.format} rig, {w} x {h} pixels, {parts}."


class Avatar:
    """A rig, loaded and moving. puppet: its engine (engine.Engine, or anything keeping the same contract)."""

    def __init__(self, puppet, info, dials=None):
        self.puppet = puppet
        self.info = info
        self.dials = dials if dials is not None else DialBoard(STANDARD_DIALS)
        for dial in getattr(puppet, "own_dials", ()):
            if dial.name not in self.dials:
                self.dials.add(dial)

    @classmethod
    def open(cls, folder, height=720, liveliness=1.0, seed=None, card=True):
        """The rig in `folder`, ready to draw `height` pixels tall. card: draw on the graphics card when it can
        be used (False: always by the processor). RigError, in plain words, if the rig cannot be used."""
        from . import rig as rigs
        from .engine import Engine
        from .imaging import imread
        rig = rigs.read(folder)
        sheet = imread(rig.folder / rig.sheet)
        puppet = Engine(rig, sheet, height=height, liveliness=liveliness, seed=seed, card=card)
        notes = [puppet.note] if puppet.note else []
        info = RigInfo(rig.name, rig.folder, rig.canvas, len(rig.parts), notes, rig.credits)
        avatar = cls(puppet, info)
        avatar.dials.write("liveliness", liveliness, by="start")
        return avatar

    @property
    def size(self):
        """(width, height) of its pictures."""
        return self.puppet.size

    @property
    def reactions(self):
        return tuple(self.puppet.reactions)

    def own_dials(self):
        """The engine's own dials (the head's turn, the brows...), for a program to offer as sliders."""
        return tuple(getattr(self.puppet, "own_dials", ()))

    def face_point(self):
        """(x, y) in its pictures: about where its face is."""
        return self.puppet.face_point()

    # ---- driving it
    def trigger(self, what):
        """A one-off reaction: one of `reactions`."""
        if what not in self.reactions:
            raise ValueError(f'"{what}" is not one of its reactions ({", ".join(self.reactions)}).')
        self.puppet.trigger(what)

    def update(self, dt):
        """Read the dials, then move on by dt seconds."""
        d, p = self.dials, self.puppet
        p.motion = d.value("liveliness")
        p.set_look(d.value("look_x"), d.value("look_y"))
        p.set_voice_level(d.value("voice"))
        p.set_speaking(d.value("speaking") >= 0.5)
        p.set_thinking(d.value("thinking") >= 0.5)
        p.set_vowel(d.value("vowel_open"), d.value("vowel_wide"))
        p.set_dials({n: d.value(n) for n in d.names() if n not in STANDARD_NAMES})
        left = min(max(float(dt), 0.0), LONGEST)
        while left > 1e-9:
            step = min(STEP, left)
            p.update(step)
            left -= step

    def render(self):
        """The picture now: premultiplied BGRA (the same buffer every time; copy it to keep it)."""
        return self.puppet.render()

    def close(self):
        """Let go of what it holds outside Python (the graphics card): when it will not be drawn again."""
        self.puppet.close()
