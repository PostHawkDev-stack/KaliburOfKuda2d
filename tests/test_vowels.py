# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Vowels (kalibur2d/vowels.py and the mouth): hearing the voice's vowels, and the mouth taking their shape.
The vowels' shapes and the pretend voice need nothing but Python; hearing needs numpy; the mouth needs numpy
and OpenCV.

The made-up voice the checks hear is our own: the harmonics of a pitch up to 5 kHz, each as loud as a falling
source and three resonances make it (the general second-order resonance curve), with a little vibrato and a
little hiss."""
import math
import random
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402
from support import fakesound  # noqa: E402
from kalibur2d import STANDARD_DIALS, DialBoard  # noqa: E402
from kalibur2d.vowels import FORMANTS, LETTERS, SHAPES, nearest, shape_of, shares  # noqa: E402
from kalibur2d_app.inputs.pretend_voice import PretendVoice  # noqa: E402

try:
    import numpy as np
    HEARS = True
except ImportError:
    np = None
    HEARS = False
NEEDS_NUMPY = "needs numpy"


def voice(f1, f2, f0=150.0, seconds=0.25, rate=48000, level=0.15, seed=0):
    """A made-up voice saying one vowel with formants f1 and f2 (Hz) at pitch f0."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * rate)) / rate
    f3 = max(2700.0, f2 + 600.0)
    k = np.arange(1, int(5000 / f0) + 1)
    f = k * f0
    amp = 1.0 / k                                              # the source falls by 6 dB an octave
    for F, B in ((f1, 80.0), (f2, 110.0), (f3, 160.0)):
        amp = amp / np.sqrt((1 - (f / F) ** 2) ** 2 + (f * B / F ** 2) ** 2)
    phase = rng.uniform(0, 2 * np.pi, len(k))
    wobble = 1 + 0.01 * np.sin(2 * np.pi * 5 * t)
    x = (amp[:, None] * np.cos(2 * np.pi * f[:, None] * np.cumsum(wobble)[None, :] / rate + phase[:, None])).sum(0)
    x = x / np.sqrt(np.mean(x * x)) * level
    return x + 0.0005 * rng.standard_normal(len(t))


class Shapes(unittest.TestCase):
    def test_each_vowel_is_its_own_shape_and_the_shares_add_up(self):
        for letter, (open_, wide) in SHAPES.items():
            s = shares(open_, wide)
            self.assertAlmostEqual(sum(s.values()), 1.0, places=9)
            self.assertGreater(s[letter], 0.9, letter)
            self.assertEqual(nearest(open_, wide), letter)
        between = shares(*[(a + b) / 2 for a, b in zip(SHAPES["a"], SHAPES["o"])])
        self.assertAlmostEqual(between["a"], between["o"], places=6, msg="half way: half and half")

    def test_vowels_by_letter(self):
        self.assertEqual(shape_of("I"), SHAPES["i"])
        self.assertEqual(shape_of(" u "), SHAPES["u"])
        for bad in ("y", "", "ae", None, 3):
            with self.assertRaises(ValueError):
                shape_of(bad)
        self.assertEqual(LETTERS, ("a", "e", "i", "o", "u"))
        self.assertEqual(set(FORMANTS), set(SHAPES))

    def test_the_pretend_voice_says_vowels(self):
        dials = DialBoard(STANDARD_DIALS)
        v = PretendVoice(seed=3)
        v.start(0.0, seconds=4.0)
        seen = set()
        for k in range(120):
            v.poll(k / 30, dials)
            if dials.value("speaking") >= 0.5 and dials.writers("vowel_wide"):
                seen.add(nearest(dials.value("vowel_open"), dials.value("vowel_wide")))
        self.assertEqual(seen, set(LETTERS), "every vowel, in a few seconds")
        said = [s[3] for s in v.syllables]
        self.assertFalse(any(a == b for a, b in zip(said, said[1:])), "never the same vowel twice running")
        v.poll(10.0, dials)
        self.assertEqual(dials.writers("vowel_open") + dials.writers("vowel_wide"), [], "and they are let go after")


@unittest.skipUnless(HEARS, NEEDS_NUMPY)
class Hearing(unittest.TestCase):
    def setUp(self):
        global VowelEar
        from kalibur2d.vowels import VowelEar

    def say(self, ear, letters, scale=1.0, f0=150.0, seed=0):
        """Each letter for a quarter of a second; the vowel heard most in the second half of each."""
        heard = []
        for k, letter in enumerate(letters):
            f1, f2 = FORMANTS[letter]
            sound = voice(f1 * scale, f2 * scale, f0=f0, seed=seed + k)
            got = []
            for i in range(0, len(sound), 480):
                ear.hear(sound[i:i + 480])
                if ear.heard:
                    got.append(ear.letter)
            half = got[len(got) // 2:]
            heard.append(max(set(half), key=half.count) if half else None)
        return heard

    def test_it_hears_the_five_vowels_in_lower_middle_and_higher_voices(self):
        order = list(LETTERS) * 6
        random.Random(1).shuffle(order)
        for name, scale, f0 in (("lower", 0.9, 115.0), ("middle", 1.0, 160.0), ("higher", 1.14, 210.0)):
            with self.subTest(voice=name):
                ear = VowelEar(48000)
                heard = self.say(ear, order, scale, f0)
                right = sum(a == b for a, b in zip(order, heard))
                self.assertGreaterEqual(right, 29, f"{name}: heard {''.join(h or '.' for h in heard)} "
                                                   f"for {''.join(order)}")
                if name == "lower":
                    self.assertLess(ear.shift, -0.03, "it moves the vowels down for a lower voice")
                if name == "higher":
                    self.assertGreater(ear.shift, 0.03, "and up for a higher one")

    def test_its_formants_are_near_the_voices_and_its_shape_is_the_vowels(self):
        ear = VowelEar(48000)
        for letter in LETTERS:
            self.say(ear, [letter])
            f1, f2 = FORMANTS[letter]
            self.assertLess(abs(ear.formants[0] / f1 - 1), 0.1, f"{letter}: F1 {ear.formants[0]:.0f} for {f1:.0f}")
            self.assertLess(abs(ear.formants[1] / f2 - 1), 0.1, f"{letter}: F2 {ear.formants[1]:.0f} for {f2:.0f}")
            self.assertLess(math.hypot(ear.open - SHAPES[letter][0], ear.wide - SHAPES[letter][1]), 0.15, letter)

    def test_silence_and_a_hiss_are_not_vowels_and_the_last_one_holds(self):
        ear = VowelEar(48000)
        self.say(ear, ["i"])
        rng = np.random.default_rng(5)
        for sound in (np.zeros(4800), 0.2 * rng.standard_normal(4800)):        # silence, then a loud "sss"
            for i in range(0, len(sound), 480):
                ear.hear(sound[i:i + 480])
                if i >= 3 * 480:                                    # once the last 30 ms hold none of the vowel
                    self.assertFalse(ear.heard)
            self.assertEqual(ear.letter, "i")

    def test_it_takes_any_size_of_piece_and_other_rates(self):
        a = voice(*FORMANTS["o"], seconds=0.3, rate=16000)
        ear = VowelEar(16000)
        for i in range(0, len(a), 77):
            ear.hear(a[i:i + 77])
        self.assertEqual(ear.letter, "o")
        ear.hear([])
        self.assertEqual(ear.looks, int(0.3 / 0.01) - 2, "one look every 10 ms once 30 ms are there")

    def test_it_is_quick(self):
        ear = VowelEar(48000)
        sound = np.concatenate([voice(*FORMANTS[v], seed=i) for i, v in enumerate("aeiou")])
        t0 = time.perf_counter()
        for i in range(0, len(sound), 480):
            ear.hear(sound[i:i + 480])
        spent = (time.perf_counter() - t0) / (len(sound) / 480)
        self.assertLess(spent, 0.003, f"{spent * 1000:.2f} ms of work for each 10 ms of sound")


@unittest.skipUnless(HEARS, NEEDS_NUMPY)
class Microphone(unittest.TestCase):
    def test_the_microphone_hears_a_vowel_and_writes_its_shape(self):
        from kalibur2d_app.inputs.microphone import Microphone
        mic_ = fakesound.Microphone("Pretend microphone", channels=2)
        mic_.sound = voice(*FORMANTS["i"], seconds=1.0, seed=2)
        mic = Microphone(loader=fakesound.loader(fakesound.SoundCard(mic_)), retry=0.2)
        dials = DialBoard(STANDARD_DIALS)
        self.assertTrue(mic.turn_on())
        try:
            end = time.monotonic() + 5.0
            while time.monotonic() < end:
                mic.poll(time.monotonic(), dials)
                if mic.vowel == "i" and dials.value("speaking") >= 0.5 and dials.value("vowel_wide") > 0.8:
                    break
                time.sleep(0.03)
            self.assertEqual(mic.vowel, "i", mic.words()[0])
            self.assertGreater(dials.value("vowel_wide"), 0.6)
            self.assertLess(dials.value("vowel_open"), 0.4)
            self.assertIn('("i")', mic.words()[0], "the control window says which vowel it hears")
            mic.set_vowels(False, dials)
            self.assertEqual(dials.writers("vowel_open") + dials.writers("vowel_wide"), [])
            mic.poll(time.monotonic(), dials)
            self.assertEqual(dials.writers("vowel_wide"), [], "switched off, it writes no vowels")
            self.assertEqual(dials.value("vowel_open"), 1.0, "and the mouth opens with loudness alone")
        finally:
            mic.close()


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Mouth(unittest.TestCase):
    def setUp(self):
        from kalibur2d import Avatar
        from support import critter
        self.avatar = Avatar.open(critter.rig(), height=280, seed=1)

    def talk(self, letter=None, seconds=0.5, level=0.8):
        d = self.avatar.dials
        d.write("voice", level, by="test")
        d.write("speaking", 1.0, by="test")
        if letter is None:
            d.release("vowel_open", "test")
            d.release("vowel_wide", "test")
        else:
            d.write("vowel_open", SHAPES[letter][0], by="test")
            d.write("vowel_wide", SHAPES[letter][1], by="test")
        for _ in range(int(seconds * 30)):
            self.avatar.update(1 / 30)
        return dict(self.avatar.puppet.values)

    def test_a_vowel_shapes_the_mouth_and_its_opening_is_shared_among_the_vowels(self):
        plain = self.talk(None)
        self.assertAlmostEqual(plain["mouth"], 0.8, places=3, msg="no vowel: loudness alone, as before")
        self.assertAlmostEqual(plain["mouth_wide"], 0.0, places=3)
        a, i, u = self.talk("a"), self.talk("i"), self.talk("u")
        self.assertAlmostEqual(a["mouth"], 0.8, places=3, msg="an a opens it as far as loudness says")
        self.assertAlmostEqual(i["mouth"] / a["mouth"], 0.45 + 0.55 * SHAPES["i"][0], delta=0.02,
                               msg="an i opens it about half as far")
        self.assertGreater(i["mouth_wide"], 0.95)
        self.assertLess(u["mouth_wide"], -0.95)
        for values, letter in ((a, "a"), (i, "i"), (u, "u")):
            total = sum(values[f"vowel_{v}"] for v in LETTERS)
            self.assertAlmostEqual(total, values["mouth"], places=6, msg="the five add up to the mouth")
            self.assertGreater(values[f"vowel_{letter}"], 0.9 * values["mouth"], letter)

    def test_the_lips_follow_the_vowels_smoothly_and_relax_when_it_stops(self):
        self.talk("i")
        d = self.avatar.dials
        d.write("vowel_open", SHAPES["u"][0], by="test")
        d.write("vowel_wide", SHAPES["u"][1], by="test")
        self.avatar.update(1 / 30)
        midway = self.avatar.puppet.values["mouth_wide"]
        self.assertTrue(-0.9 < midway < 0.9, f"not at once ({midway:.2f} after one picture)")
        for _ in range(9):
            self.avatar.update(1 / 30)
        self.assertLess(self.avatar.puppet.values["mouth_wide"], -0.95, "but within a third of a second")
        d.write("speaking", 0.0, by="test")
        for _ in range(15):
            self.avatar.update(1 / 30)
        v = self.avatar.puppet.values
        self.assertLess(abs(v["mouth_wide"]), 0.05, "relaxed when it stops speaking")
        self.assertLess(v["mouth"], 0.01)
        self.assertLess(max(v[f"vowel_{x}"] for x in LETTERS), 0.01)

    def test_each_vowel_shows_its_own_mouth_picture_and_the_closed_one_gives_way(self):
        from kalibur2d import STANDARD_DIALS
        self.assertLessEqual({"vowel_open", "vowel_wide"}, {d.name for d in STANDARD_DIALS})
        engine = self.avatar.puppet
        for letter in LETTERS:
            self.talk(letter)
            self.assertEqual(engine._lead, letter, f"saying {letter}")
            shown = {k: float(engine.alpha[sl].mean()) for k, (sl, _) in engine.mouth["shapes"].items()}
            self.assertGreater(shown[letter], 0.9, f"{letter}'s picture is the one shown")
            self.assertLess(max(v for k, v in shown.items() if k != letter), 0.1, "and no other")
            self.assertLess(float(engine.alpha[engine.mouth["closed"]].mean()), 0.1, "the closed mouth has gone")
        self.avatar.dials.write("speaking", 0.0, by="test")
        for _ in range(20):
            self.avatar.update(1 / 30)
        self.assertGreater(float(engine.alpha[engine.mouth["closed"]].mean()), 0.95, "and is back when it stops")


if __name__ == "__main__":
    unittest.main(verbosity=2)
