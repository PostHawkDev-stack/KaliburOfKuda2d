# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Moods (kalibur/moods.py): offsets that fade in and out, one mood at a time, reactions now and then.
Needs nothing but Python."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401
from kalibur2d.dials import DialBoard, Dial  # noqa: E402
from kalibur2d.moods import BUILT_IN, Mood, MoodPlayer  # noqa: E402

DIALS = (Dial("look_x", -1, 0, 1), Dial("look_y", -1, 0, 1), Dial("liveliness", 0, 1, 3))


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class Moods(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.dials = DialBoard(DIALS, clock=self.clock)
        self.player = MoodPlayer(seed=3)
        self.fired = []

    def step(self, until, dt=1 / 30):
        while self.clock.now < until - 1e-9:
            self.clock.now += dt
            self.player.update(self.clock.now, self.dials, self.fired.append,
                               ("blink", "happy", "curious", "flutter"))

    def test_a_mood_fades_in_on_top_of_what_else_drives_the_dials(self):
        self.dials.write("look_x", 0.2, by="mouse", priority=10)
        self.player.choose("shy", 0.0)
        self.step(0.4)
        half = self.dials.value("look_x")
        self.assertTrue(-0.25 < half < 0.2, half)
        self.step(2.0)
        self.assertAlmostEqual(self.dials.value("look_x"), 0.2 - 0.45, places=6, msg="the mouse, plus the mood")
        self.assertAlmostEqual(self.dials.value("look_y"), 0.45, places=6)
        self.assertAlmostEqual(self.dials.value("liveliness"), 0.7, places=6)

    def test_choosing_another_fades_one_out_while_the_other_comes_in(self):
        self.player.choose("calm", 0.0)
        self.step(3.0)
        self.player.choose("excited", 3.0)
        self.step(3.2)
        mid = self.dials.value("liveliness")
        self.step(6.0)
        self.assertAlmostEqual(self.dials.value("liveliness"), 2.2, places=6, msg="only the new mood is left")
        self.assertGreater(2.2, mid)
        self.assertEqual(self.player.current.name, "excited")

    def test_no_mood_lets_go_of_the_dials(self):
        self.player.choose("sleepy", 0.0)
        self.step(3.0)
        self.player.choose(None, 3.0)
        self.step(6.0)
        self.assertEqual(self.dials.writers("liveliness"), [])
        self.assertEqual(self.dials.value("liveliness"), 1.0)

    def test_reactions_come_now_and_then_never_like_clockwork(self):
        self.player.choose("excited", 0.0)
        self.step(60.0)
        flutters, happies = self.fired.count("flutter"), self.fired.count("happy")
        self.assertTrue(12 <= flutters <= 22, flutters)          # every 3.5 s, give or take 30 %
        self.assertTrue(10 <= happies <= 17, happies)
        self.player.choose(None, 60.0)
        before = len(self.fired)
        self.step(80.0)
        self.assertEqual(len(self.fired), before, "no mood, no reactions")

    def test_reactions_the_avatar_does_not_have_are_skipped(self):
        self.player.choose("excited", 0.0)
        for i in range(1, 600):
            self.player.update(i / 30, self.dials, self.fired.append, ("blink",))
        self.assertEqual(self.fired, [])

    def test_mistakes_are_said_plainly(self):
        with self.assertRaises(ValueError) as e:
            self.player.choose("grumpy", 0.0)
        self.assertIn("calm", str(e.exception))
        with self.assertRaises(ValueError):
            Mood("x", "X", every=(("happy", 0),))
        self.assertEqual(len({m.name for m in BUILT_IN}), len(BUILT_IN))


if __name__ == "__main__":
    unittest.main()
