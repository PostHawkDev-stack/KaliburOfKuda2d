# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""What drives the avatar (kalibur2d_app/inputs): the mouse and the pretend voice. The microphone, the hotkeys
and remote control have checks of their own (test_microphone.py, test_hotkeys.py, test_remote.py).
Needs nothing but Python."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401
from kalibur2d import STANDARD_DIALS, DialBoard  # noqa: E402
from kalibur2d_app.inputs.hotkeys import Hotkeys  # noqa: E402
from kalibur2d_app.inputs.mouse import MouseLook, lean  # noqa: E402
from kalibur2d_app.inputs.pretend_voice import PretendVoice, plan  # noqa: E402
from kalibur2d_app.inputs.remote import RemoteControl  # noqa: E402


def dials():
    return DialBoard(STANDARD_DIALS)


class Mouse(unittest.TestCase):
    def test_the_lean_is_soft_and_never_reaches_the_end(self):
        self.assertEqual(lean(0), 0.0)
        self.assertAlmostEqual(lean(1), 0.848, places=3)
        self.assertAlmostEqual(lean(-1), -lean(1))
        self.assertLess(lean(1000), 1.0)
        self.assertTrue(lean(0.2) < lean(0.5) < lean(2))

    def test_it_looks_toward_the_pointer(self):
        d = dials()
        pointer = [(1500, 300)]
        m = MouseLook(lambda: pointer[0], lambda: (500, 600), lambda: (960, 540))
        m.poll(0, d)
        self.assertGreater(d.value("look_x"), 0.5, "the pointer is far to the right")
        self.assertLess(d.value("look_y"), -0.3, "and above the face")
        pointer[0] = (500, 600)
        m.poll(0, d)
        self.assertEqual((d.value("look_x"), d.value("look_y")), (0.0, 0.0))
        m.stop(d)
        self.assertEqual(d.writers("look_x"), [])

    def test_nothing_is_written_while_the_avatar_is_not_on_screen(self):
        d = dials()
        MouseLook(lambda: (0, 0), lambda: None, lambda: (960, 540)).poll(0, d)
        self.assertEqual(d.writers("look_x"), [])


class Voice(unittest.TestCase):
    def test_the_plan_is_shaped_like_speech(self):
        import random
        syllables = plan(random.Random(1), 6.0)
        self.assertGreater(len(syllables), 15)
        starts = [s[0] for s in syllables]
        self.assertEqual(starts, sorted(starts))
        self.assertTrue(all(0.12 <= s[1] <= 0.24 and 0.45 <= s[2] <= 1.0 for s in syllables))
        gaps = [b[0] - (a[0] + a[1]) for a, b in zip(syllables, syllables[1:])]
        self.assertGreaterEqual(max(gaps), 0.5, "a breath in the middle")
        self.assertGreater(syllables[-1][0] + syllables[-1][1], 5.0)

    def test_it_talks_for_a_while_then_lets_go_of_the_dials(self):
        d = dials()
        v = PretendVoice(seed=2)
        v.poll(0.0, d)
        self.assertEqual(d.writers("voice"), [], "nothing before the button")
        v.start(100.0, seconds=2.0)
        levels, speaking = [], []
        t = 100.0
        while t < 103.0:
            v.poll(t, d)
            levels.append(d.value("voice"))
            speaking.append(d.value("speaking"))
            t += 1 / 30
        self.assertGreater(max(levels), 0.4, "loud bits")
        self.assertIn(0.0, levels[:60], "and quiet bits between syllables")
        self.assertGreater(sum(speaking[:60]) / 60, 0.7, "the speaking look stays on through short gaps")
        self.assertFalse(v.talking, "done")
        self.assertEqual(d.writers("voice") + d.writers("speaking"), [], "and the dials are free again")


class Built(unittest.TestCase):
    def test_every_planned_input_is_built_now_and_says_what_it_is(self):
        for thing in (Hotkeys(windows=True), RemoteControl()):
            self.assertTrue(thing.ready, thing.label)
            self.assertEqual(thing.problem, "")
            self.assertTrue(thing.label)
            self.assertFalse(thing.enabled, "off until switched on")


if __name__ == "__main__":
    unittest.main()
