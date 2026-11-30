# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Global hotkeys (kalibur2d_app/inputs/hotkeys.py) with a pretend Windows (tests/support/fakeoutputs.py):
reading "Ctrl+Alt+1", one key per action, keys another program has, presses reaching the program.
Needs nothing but Python."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401
from support.fakeoutputs import PretendKeys  # noqa: E402
from kalibur2d_app.inputs import hotkeys as H  # noqa: E402


class Reading(unittest.TestCase):
    def test_written_the_way_people_say_them(self):
        self.assertEqual(H.parse("Ctrl+Alt+1"), (H.MOD_CONTROL | H.MOD_ALT, 0x31, "Ctrl+Alt+1"))
        self.assertEqual(H.tidy("alt + ctrl+ f5"), "Ctrl+Alt+F5")
        self.assertEqual(H.tidy("shift+num7"), "Shift+Num7")
        self.assertEqual(H.tidy("Win+Space"), "Win+Space")
        self.assertEqual(H.tidy("F13"), "F13", "F13 to F24 may be used alone")
        self.assertEqual(H.tidy("ctrl+num+"), "Ctrl+Num+")
        self.assertEqual(H.tidy("  "), "")
        self.assertEqual(H.parse("Ctrl+K")[1], 0x4B)

    def test_what_cannot_be_read_is_said_plainly(self):
        for text, words in (("Ctrl+Alt", "need a key"), ("Ctrl+Ctrl+1", "twice"), ("Ctrl+1+2", "Only one key"),
                            ("Ctrl+Banana", "not a key"), ("A", "alone"), ("Space", "alone")):
            with self.assertRaises(ValueError) as e:
                H.parse(text)
            self.assertIn(words, str(e.exception), text)

    def test_every_default_reads_and_none_is_used_twice(self):
        tidy = [H.tidy(t) for t in H.DEFAULTS.values()]
        self.assertEqual(len(tidy), len(set(tidy)))
        self.assertTrue(set(H.DEFAULTS) <= set(H.ACTION_WORDS))


class Keys(unittest.TestCase):
    def setUp(self):
        self.done = []
        self.windows = PretendKeys(taken={(H.MOD_CONTROL | H.MOD_ALT, 0x35)})     # Ctrl+Alt+5 is taken
        self.keys = H.Hotkeys(do=self.done.append, make=self.windows, windows=True)

    def test_off_until_switched_on_then_presses_do_their_action(self):
        self.windows.press(H.MOD_CONTROL | H.MOD_ALT, 0x31)
        self.assertEqual(self.done, [], "nothing asked of Windows yet")
        self.assertTrue(self.keys.turn_on())
        self.assertTrue(all(mods & H.MOD_NOREPEAT for mods, _ in self.windows.registered.values()),
                        "holding a key down does not repeat")
        self.windows.press(H.MOD_CONTROL | H.MOD_ALT, 0x31)
        self.windows.press(H.MOD_CONTROL | H.MOD_SHIFT, 0x33)
        self.assertEqual(self.done, ["react:blink", "mood:shy"])
        self.keys.turn_off()
        self.assertTrue(self.windows.destroyed)
        self.assertIn("Off", self.keys.words()[0])

    def test_a_key_another_program_has_is_reported_and_the_others_work(self):
        self.keys.turn_on()
        self.assertIn("react:happy", self.keys.troubles)
        self.assertIn("another program already uses it", self.keys.words()[0])
        self.assertEqual(self.keys.words()[1], "warn")
        self.windows.press(H.MOD_CONTROL | H.MOD_ALT, 0x36)
        self.assertEqual(self.done, ["react:flutter"])

    def test_changing_keys_while_on(self):
        self.keys.turn_on()
        wrong = self.keys.set_keys({"react:happy": "Ctrl+Alt+H", "react:wink": "Ctrl+Alt+Nope",
                                    "talk": "ctrl+alt+1", "seethrough": "Alt+F9", "nonsense": "Ctrl+X"})
        self.assertIn("react:wink", wrong, "it cannot be read")
        self.assertEqual(self.keys.keys["react:wink"], "Ctrl+Alt+2", "so it keeps its old key")
        self.assertIn("talk", wrong, "Ctrl+Alt+1 is blink's")
        self.assertEqual(self.keys.keys["talk"], "")
        self.assertEqual(self.keys.troubles, {}, "Ctrl+Alt+H is free")
        self.windows.press(H.MOD_CONTROL | H.MOD_ALT, ord("H"))
        self.windows.press(H.MOD_ALT, 0x78)
        self.assertEqual(self.done, ["react:happy", "seethrough"])

    def test_without_windows_it_says_so(self):
        keys = H.Hotkeys(make=self.windows, windows=False)
        self.assertFalse(keys.turn_on())
        self.assertIn("need Windows", keys.problem)

    def test_when_windows_will_not_take_hotkeys_at_all(self):
        def refuse(on_press):
            raise OSError("no window")
        keys = H.Hotkeys(make=refuse, windows=True)
        self.assertFalse(keys.turn_on())
        self.assertIn("no window", keys.words()[0])


if __name__ == "__main__":
    unittest.main()
