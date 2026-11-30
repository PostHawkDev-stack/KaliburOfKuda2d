# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The engine's own life: breathing, sway, the nod while talking, blinks, the mouth following the voice and its
vowels, and the reactions. Needs nothing but Python. Carried over from V3 (kalibur/layered/motion.py's own motion and
the layered engine's blinking and mouth, 3.0.0a33): the same numbers.

Each update(dt, values) writes into `values`:
- breath: sin(2 pi t / 3.6), times liveliness;
- sway:   0.65 sin(2 pi t / 6.7 + a) + 0.35 sin(2 pi t / 3.3 + b) (a, b chosen at random once), times liveliness;
- nod:    the mouth, followed with a 0.12-second lag, times liveliness up to 1;
- life:   the liveliness itself;
- blink, blink_left, blink_right: 0 open to 1 shut. A blink closes over 70 ms, holds 45 ms and opens over 130 ms,
  every 2.2 to 5.8 seconds (half as often again while thinking), now and then twice; a wink shuts one eye;
- mouth: how open the mouth is: it follows the voice while speaking, opening fast (40 ms) and closing a little
  slower (90 ms); an "i" or "u" opens it less than an "a" as loud;
- mouth_wide: the lips' shape (1 spread, -1 rounded), following the vowel over about 50 ms;
- vowel_a ... vowel_u: the mouth's opening shared among the five vowels (kalibur2d/vowels.py);
- happy, curious, twitch, flutter: each reaction's shape over time from when it was set off:
    happy    a hop: sin(pi t / 0.42) for 0.42 s, then a small second hop 0.3 sin(pi (t - 0.42) / 0.3);
    curious  up by smoothstep over 0.25 s, held to 1.4 s, down by smoothstep over 0.5 s;
    twitch   e^(-t / 0.1) sin(2 pi 8 t) for 0.4 s;
    flutter  sin(2 pi 9 t), faded in over 0.12 s and out from 0.6 s to 1.0 s.
"""
import math
import random

from . import vowels

REACTIONS = ("happy", "curious", "twitch", "flutter")
LENGTH = {"happy": 0.72, "curious": 1.9, "twitch": 0.4, "flutter": 1.0}
BLINK = dict(least=2.2, most=5.8, again=0.18)
OPEN_LEAST = 0.45       # an "i" or "u" opens the mouth this much as far as an "a" does, as loud
SHAPE_FOLLOW = 0.05     # seconds: how smoothly the lips follow the vowels


def smooth01(t):
    t = min(max(float(t), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def envelope(name, t):
    """The reaction `name`, t seconds after it was set off (0 once it is over)."""
    if t < 0 or t >= LENGTH[name]:
        return 0.0
    if name == "happy":
        return math.sin(math.pi * t / 0.42) if t < 0.42 else 0.3 * math.sin(math.pi * (t - 0.42) / 0.3)
    if name == "curious":
        return smooth01(t / 0.25) if t < 1.4 else 1.0 - smooth01((t - 1.4) / 0.5)
    if name == "twitch":
        return math.exp(-t / 0.1) * math.sin(2 * math.pi * 8 * t)
    return math.sin(2 * math.pi * 9 * t) * smooth01(t / 0.12) * (1.0 - smooth01((t - 0.6) / 0.4))


class Life:
    """The engine's own values over time. rng: random.Random (a seed gives the same life every time)."""

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.phase = (self.rng.uniform(0, 2 * math.pi), self.rng.uniform(0, 2 * math.pi))
        self.t = 0.0
        self.started = {}
        self.nod = 0.0
        self.shape = [1.0, 0.0]                 # the lips' (open, wide), followed smoothly
        self.mouth = 0.0
        self._blink_t0 = None
        self._wink = None
        self._again = False
        self._next_blink = self.rng.uniform(1.0, 3.0)

    def trigger(self, name):
        if name == "blink":
            self._start_blink()
        elif name == "wink":
            self._start_blink(self.rng.choice("LR"))
        elif name in REACTIONS:
            self.started[name] = self.t
        else:
            raise ValueError(f'"{name}" is not a reaction.')

    def _start_blink(self, wink=None):
        if self._blink_t0 is None:
            self._blink_t0, self._wink = self.t, wink

    def update(self, dt, v):
        """Move on by dt seconds. `v` holds the dials (voice, speaking, thinking, vowel_open, vowel_wide,
        liveliness); the engine's own values are written into it."""
        self.t += dt
        t = self.t
        life = max(float(v.get("liveliness", 1.0)), 0.0)
        speaking = v.get("speaking", 0.0) >= 0.5
        aim = (v.get("vowel_open", 1.0), v.get("vowel_wide", 0.0)) if speaking else (1.0, 0.0)
        k = 1.0 - math.exp(-dt / SHAPE_FOLLOW) if dt > 0 else 0.0
        self.shape = [s + (a - s) * k for s, a in zip(self.shape, aim)]
        level = v.get("voice", 0.0) * (OPEN_LEAST + (1.0 - OPEN_LEAST) * self.shape[0]) if speaking else 0.0
        rate = dt / 0.04 if level > self.mouth else dt / 0.09        # opens fast, closes a little slower
        self.mouth += (level - self.mouth) * min(1.0, rate)
        v["mouth"] = self.mouth
        v["mouth_wide"] = self.shape[1]
        for letter, share in vowels.shares(*self.shape).items():
            v[f"vowel_{letter}"] = share * self.mouth
        # blinking
        if t >= self._next_blink:
            self._start_blink()
            self._again = self.rng.random() < BLINK["again"]
            self._next_blink = t + self.rng.uniform(BLINK["least"], BLINK["most"]) * \
                (1.5 if v.get("thinking", 0.0) >= 0.5 else 1.0)
        closure = 0.0
        if self._blink_t0 is not None:
            tb = t - self._blink_t0
            if tb < 0.07:
                closure = tb / 0.07
            elif tb < 0.115:
                closure = 1.0
            elif tb < 0.245:
                closure = 1.0 - (tb - 0.115) / 0.13
            else:
                self._blink_t0 = None
                wink, self._wink = self._wink, None
                if self._again and wink is None:
                    self._again = False
                    self._next_blink = t + 0.12
        left = right = closure
        if self._wink == "L":
            right = 0.0
        elif self._wink == "R":
            left = 0.0
        v["blink_left"], v["blink_right"], v["blink"] = left, right, max(left, right)
        # breathing, sway, the nod, the reactions
        self.nod += (self.mouth - self.nod) * (1.0 - math.exp(-max(dt, 0.0) / 0.12))
        a, b = self.phase
        v["breath"] = math.sin(2 * math.pi * t / 3.6) * life
        v["sway"] = (0.65 * math.sin(2 * math.pi * t / 6.7 + a) + 0.35 * math.sin(2 * math.pi * t / 3.3 + b)) * life
        v["nod"] = self.nod * min(life, 1.0)
        v["life"] = life
        for name in REACTIONS:
            start = self.started.get(name)
            v[name] = envelope(name, t - start) if start is not None else 0.0
