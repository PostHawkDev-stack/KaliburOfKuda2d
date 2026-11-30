# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A pretend voice for the "Test talking" button: a few seconds of loudness shaped like speech, so you can see
the mouth, its vowel shapes, the speaking look and the nod without a microphone. Needs nothing but Python.

Our own recipe: words of two to four syllables; each syllable 0.12 to 0.24 s long, its loudness rising and
falling as sin(pi u)^0.7 (u from 0 to 1 across it) times a random strength from 0.45 to 1, and its vowel one of
a, e, i, o, u at random, never the same twice running (written to "vowel_open" and "vowel_wide", as the
microphone does); short gaps between syllables, longer ones between words, and a breath in the middle. The
speaking look follows a SpeechGate (kalibur2d/speech.py), as the microphone's does.
"""
import math
import random

from kalibur2d.dials import VOICE
from kalibur2d.speech import SpeechGate
from kalibur2d.vowels import LETTERS, SHAPES

from . import Input


def plan(rng, seconds):
    """[(start, length, strength, vowel)] of syllables from 0 to about `seconds`."""
    out, t = [], 0.05
    breath_at = seconds * rng.uniform(0.4, 0.6)
    breathed = False
    while t < seconds:
        for _ in range(rng.randint(2, 4)):
            length = rng.uniform(0.12, 0.24)
            vowel = rng.choice([v for v in LETTERS if not out or v != out[-1][3]])     # never the same twice running
            out.append((t, length, rng.uniform(0.45, 1.0), vowel))
            t += length + rng.uniform(0.02, 0.06)
        t += rng.uniform(0.12, 0.30)
        if not breathed and t >= breath_at:
            t += 0.5
            breathed = True
    return out


class PretendVoice(Input):
    name = "pretend voice"
    label = "Test talking"

    def __init__(self, seed=None, priority=VOICE):
        self.rng = random.Random(seed)
        self.priority = priority
        self.gate = SpeechGate()
        self.started = None
        self.syllables = []
        self.seconds = 0.0

    @property
    def talking(self):
        return self.started is not None

    def start(self, now, seconds=6.0):
        self.started = float(now)
        self.seconds = float(seconds)
        self.syllables = plan(self.rng, self.seconds)
        self.gate.reset()

    def level(self, now):
        """How loud it is at `now`, 0 to 1."""
        return self._now(now)[0]

    def vowel(self, now):
        """The vowel it is saying at `now` (the last one, between syllables), or None before the first."""
        return self._now(now)[1]

    def _now(self, now):
        if self.started is None:
            return 0.0, None
        t = now - self.started
        said = None
        for start, length, strength, vowel in self.syllables:
            if start <= t < start + length:
                return strength * math.sin(math.pi * (t - start) / length) ** 0.7, vowel
            if start > t:
                break
            said = vowel
        return 0.0, said

    def poll(self, now, dials):
        if self.started is None:
            return
        if now - self.started > self.seconds + self.gate.hold + 0.1:
            self.started = None
            self.stop(dials)
            return
        level, vowel = self._now(now)
        speaking = self.gate.update(now, level)
        dials.write("voice", level, by=self.name, priority=self.priority)
        dials.write("speaking", 1.0 if speaking else 0.0, by=self.name, priority=self.priority)
        if vowel is not None:
            open_, wide = SHAPES[vowel]
            dials.write("vowel_open", open_, by=self.name, priority=self.priority)
            dials.write("vowel_wide", wide, by=self.name, priority=self.priority)
