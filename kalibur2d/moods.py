# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Moods: a named way of being that lasts until another one is chosen. Needs nothing but Python. Carried over from
V3 (3.0.0a33, kalibur/moods.py); in V4 each mood shows on the face too.

A mood is made of:
- dial offsets, added on top of whatever else drives the dials ("add" values, kalibur2d/dials.py): looking a
  little down and aside, moving more or less;
- reactions it repeats now and then (cheerful: a happy bounce every few seconds), each time after a slightly
  different wait so it never looks mechanical;
- a fade: it comes in and goes out over `fade` seconds (the offsets grow and shrink smoothly, by smoothstep).

Only one mood at a time. Choosing another fades the old one out while the new one fades in.

What a mood can show depends on the engine's own dials (kalibur2d/engine.py: brows, smile, lids). A mood's
offsets for dials an avatar does not have (blush, so far) are left out.
"""
import random


def smooth01(t):
    """0 below 0, 1 above 1, and the S-shaped step 3t^2 - 2t^3 between (as kalibur2d/imaging.py, without numpy)."""
    t = min(max(float(t), 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Mood:
    """name: short id. label: for people. adds: {dial: offset}. every: ((reaction, seconds), ...)."""

    __slots__ = ("name", "label", "adds", "every", "fade", "about")

    def __init__(self, name, label, adds=None, every=(), fade=0.8, about=""):
        self.name, self.label, self.about = str(name), str(label), str(about)
        self.adds = {str(k): float(v) for k, v in (adds or {}).items()}
        self.every = tuple((str(r), float(s)) for r, s in every)
        if any(s <= 0 for _, s in self.every):
            raise ValueError(f'The mood "{name}" repeats a reaction every 0 seconds or less.')
        self.fade = max(float(fade), 0.0)


BUILT_IN = (
    Mood("calm", "Calm", {"liveliness": -0.45, "look_y": 0.12, "smile": 0.25, "lids": 0.15}, fade=1.5,
         about="moves less, eyes a little lowered, a soft smile"),
    Mood("cheerful", "Cheerful", {"liveliness": 0.5, "look_y": -0.1, "smile": 0.75, "brows": 0.25},
         (("happy", 6.0),), about="livelier and smiling, a happy bounce now and then"),
    Mood("shy", "Shy", {"look_x": -0.45, "look_y": 0.45, "liveliness": -0.3, "blush": 0.8, "smile": 0.2,
                        "brows": 0.2}, (("blink", 3.5),),
         about="looks down and away, blushing, moves less, blinks more"),
    Mood("curious", "Curious", {"look_y": -0.25, "brows": 0.55}, (("curious", 5.0),),
         about="looks up a little, brows raised, perks up now and then"),
    Mood("sleepy", "Sleepy", {"liveliness": -0.75, "look_y": 0.35, "lids": 0.55, "brows": -0.2},
         (("blink", 2.5),), fade=2.5, about="barely moves, eyelids heavy, slow blinks"),
    Mood("excited", "Excited", {"liveliness": 1.2, "smile": 0.9, "brows": 0.45, "blush": 0.3},
         (("flutter", 3.5), ("happy", 4.5)), fade=0.4, about="moves a lot, beaming, flutters and bounces"),
)
BY_NAME = {m.name: m for m in BUILT_IN}
WRITER = "mood"


class MoodPlayer:
    """Plays one mood at a time onto an avatar's dials. Call update(now, dials, trigger, reactions) every
    picture; trigger(name) sets off a reaction, `reactions` lists the ones the avatar has."""

    def __init__(self, moods=BUILT_IN, seed=None):
        self.moods = {m.name: m for m in moods}
        self.rng = random.Random(seed)
        self.current = None                 # the mood chosen (None: no mood)
        self._layers = []                   # [mood, start, weight at start, target 0 or 1] fading or held
        self._next = {}                     # reaction -> when it next happens

    def names(self):
        return list(self.moods)

    def choose(self, name, now):
        """Choose a mood by name, or None (or "none") for no mood. Unknown names raise ValueError."""
        if name in (None, "", "none"):
            mood = None
        else:
            mood = self.moods.get(str(name))
            if mood is None:
                raise ValueError(f'There is no mood called "{name}". There are: {", ".join(self.moods)}.')
        if mood is self.current:
            return
        layers = []
        for layer in self._layers:          # whatever shows now fades out from where it is
            weight = self._weight(layer, now)
            if weight > 0:
                layers.append([layer[0], now, weight, 0.0])
        if mood is not None:
            layers = [layer for layer in layers if layer[0] is not mood]
            start = next((self._weight(layer, now) for layer in self._layers if layer[0] is mood), 0.0)
            layers.append([mood, now, start, 1.0])
            self._next = {r: now + self._wait(s) for r, s in mood.every}
        else:
            self._next = {}
        self.current = mood
        self._layers = layers

    def _wait(self, seconds):
        return seconds * self.rng.uniform(0.7, 1.3)

    @staticmethod
    def _weight(layer, now):
        mood, start, from_, to = layer
        if mood.fade <= 0:
            return to
        t = min(max((now - start) / mood.fade, 0.0), 1.0)
        return from_ + (to - from_) * smooth01(t)

    def offsets(self, now):
        """{dial: offset} of every mood that shows now, by how far each has faded in."""
        total = {}
        keep = []
        for layer in self._layers:
            weight = self._weight(layer, now)
            if weight <= 0 and layer[3] == 0.0:
                continue                     # faded out: forget it
            keep.append(layer)
            for dial, offset in layer[0].adds.items():
                total[dial] = total.get(dial, 0.0) + offset * weight
        self._layers = keep
        return total

    def update(self, now, dials, trigger=None, reactions=()):
        offsets = self.offsets(now)
        for name in dials.names():
            if name in offsets:
                dials.write(name, offsets[name], by=WRITER, mode="add", hold=1.0)
            else:
                dials.release(name, WRITER)
        if trigger is None or self.current is None:
            return
        for reaction, when in list(self._next.items()):
            if now >= when:
                seconds = dict(self.current.every)[reaction]
                self._next[reaction] = now + self._wait(seconds)
                if reaction in reactions:
                    trigger(reaction)

    def release(self, dials):
        dials.release_all(WRITER)
