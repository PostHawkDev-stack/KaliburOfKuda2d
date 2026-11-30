# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Dials (kalibur2d/dials.py): what drives the avatar, and who wins when several things set the same one.
Needs nothing but Python."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401  (finds the KaliburOfKuda folder)
from kalibur2d.dials import MOUSE, PANEL, REMOTE, VOICE, Dial, DialBoard


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


def board(clock=None):
    return DialBoard([Dial("look_x", -1, 0, 1), Dial("voice", 0, 0, 1), Dial("liveliness", 0, 1, 3)],
                     clock=clock or Clock())


class Dials(unittest.TestCase):
    def test_a_dial_rests_until_written(self):
        b = board()
        self.assertEqual(b.value("look_x"), 0.0)
        self.assertEqual(b.value("liveliness"), 1.0)
        self.assertEqual(b.values(), {"look_x": 0.0, "voice": 0.0, "liveliness": 1.0})

    def test_the_highest_priority_wins_and_on_a_tie_the_newest(self):
        b = board()
        b.write("look_x", 0.5, by="mouse", priority=MOUSE)
        self.assertEqual(b.value("look_x"), 0.5)
        b.write("look_x", -0.25, by="panel", priority=PANEL)
        self.assertEqual(b.value("look_x"), -0.25, "the panel counts more than the mouse")
        b.write("look_x", 0.8, by="mouse", priority=MOUSE)
        self.assertEqual(b.value("look_x"), -0.25, "writing again does not raise the mouse's priority")
        b.write("look_x", 0.1, by="other", priority=PANEL)
        self.assertEqual(b.value("look_x"), 0.1, "same priority: the newest counts")
        b.release("look_x", "other")
        b.release("look_x", "panel")
        self.assertEqual(b.value("look_x"), 0.8, "released: the next one down counts again")
        b.release_all("mouse")
        self.assertEqual(b.value("look_x"), 0.0, "nobody writes it: it rests")

    def test_add_values_go_on_top_and_the_result_stays_in_range(self):
        b = board()
        b.write("look_x", 0.25, by="mood", mode="add")
        self.assertEqual(b.value("look_x"), 0.25, "on top of the rest")
        b.write("look_x", 0.5, by="mouse", priority=MOUSE)
        b.write("look_x", 0.5, by="tilt", mode="add")
        self.assertEqual(b.value("look_x"), 1.0, "0.5 + 0.25 + 0.5, kept at the highest setting")
        b.write("look_x", -5, by="panel", priority=PANEL)
        self.assertEqual(b.value("look_x"), -1.0, "kept at the lowest setting")

    def test_a_held_value_stops_counting_when_its_time_is_up(self):
        clock = Clock()
        b = board(clock)
        b.write("voice", 0.7, by="remote", priority=REMOTE, hold=2.0)
        b.write("voice", 0.2, by="mic", priority=VOICE)
        self.assertEqual(b.value("voice"), 0.7)
        clock.now += 1.9
        self.assertEqual(b.value("voice"), 0.7)
        clock.now += 0.2
        self.assertEqual(b.value("voice"), 0.2, "the other program stopped talking: the microphone counts again")
        self.assertEqual([w[0] for w in b.writers("voice")], ["mic"])

    def test_writers_lists_the_one_that_counts_first(self):
        b = board()
        b.write("look_x", 0.1, by="mouse", priority=MOUSE)
        b.write("look_x", 0.2, by="panel", priority=PANEL)
        b.write("look_x", 0.3, by="mood", mode="add")
        self.assertEqual([w[0] for w in b.writers("look_x")], ["panel", "mouse", "mood"])

    def test_mistakes_are_said_in_plain_words(self):
        b = board()
        with self.assertRaises(KeyError) as e:
            b.write("smile", 1, by="x")
        self.assertIn('no dial called "smile"', str(e.exception))
        for bad in (float("nan"), float("inf"), "loud", None):
            with self.assertRaises(ValueError):
                b.write("voice", bad, by="x")
        with self.assertRaises(ValueError):
            b.write("voice", 0.5, by="x", mode="multiply")
        with self.assertRaises(ValueError):
            b.write("voice", 0.5, by="x", hold=-1)
        with self.assertRaises(ValueError):
            b.add(Dial("voice", 0, 0, 1))
        for lowest, rest, highest in ((1, 0, 0), (0, 2, 1), (0, 0, 0)):
            with self.assertRaises(ValueError):
                Dial("bad", lowest, rest, highest)
        self.assertEqual(b.value("voice"), 0.0, "nothing half-written stays behind")


if __name__ == "__main__":
    unittest.main()
