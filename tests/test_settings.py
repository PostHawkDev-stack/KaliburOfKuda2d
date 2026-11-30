# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Settings (kalibur2d_app/settings.py): defaults, ranges, a broken file kept aside, safe saving.
Needs nothing but Python."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401
from kalibur2d_app.settings import SCHEMA, Settings, fit  # noqa: E402


def place():
    return Path(tempfile.mkdtemp()) / "data" / "settings.json"


class SettingsFile(unittest.TestCase):
    def test_a_new_computer_gets_the_defaults_and_nothing_is_written_until_something_changes(self):
        path = place()
        s = Settings(path)
        self.assertEqual(s.get("height"), 720)
        self.assertEqual(s.get("background"), "#00FF00")
        self.assertFalse(path.exists())
        s.set("fps", 60)
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved["fps"], 60)
        self.assertEqual(saved["settings_version"], 1)
        self.assertEqual(Settings(path).get("fps"), 60, "read back next time")
        self.assertFalse(path.with_name("settings.json.part").exists(), "no half-written file left over")

    def test_values_are_made_to_fit(self):
        self.assertEqual(fit("height", 99999), 2160)
        self.assertEqual(fit("height", "900"), 900)
        self.assertEqual(fit("height", True), 720, "yes or no is not a size")
        self.assertEqual(fit("liveliness", float("nan")), 1.0)
        self.assertEqual(fit("liveliness", -3), 0.0)
        self.assertEqual(fit("background", "#ff00ff"), "#FF00FF")
        self.assertEqual(fit("background", "pink"), "#00FF00")
        self.assertEqual(fit("card", 0), False)
        self.assertEqual(fit("card", "no"), True)
        self.assertEqual(fit("output_place", [-1200, 40]), [-1200, 40])
        self.assertIsNone(fit("output_place", [10 ** 9, 0]))
        self.assertIsNone(fit("output_place", "far away"))
        self.assertEqual(fit("rig", "x" * 5000), "x" * 2000)
        for key, (default, *_rest) in SCHEMA.items():
            self.assertEqual(fit(key, default), default, key)

    def test_a_broken_file_is_kept_aside_and_unknown_settings_are_kept(self):
        path = place()
        path.parent.mkdir(parents=True)
        path.write_text("{this is not json", encoding="utf-8")
        s = Settings(path)
        self.assertEqual(s.get("fps"), 30)
        self.assertTrue(path.with_name("settings.broken.json").exists())
        self.assertIn("settings.broken.json", s.notes[0])
        path.write_text(json.dumps({"fps": 24, "from_a_newer_version": {"a": 1}}), encoding="utf-8")
        s = Settings(path)
        s.set("height", 540)
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual((saved["fps"], saved["height"]), (24, 540))
        self.assertEqual(saved["from_a_newer_version"], {"a": 1})

    def test_a_check_run_changes_nothing_on_disk(self):
        path = place()
        s = Settings(path, save=False)
        s.set("rig", "somewhere")
        self.assertEqual(s.get("rig"), "somewhere")
        self.assertFalse(path.exists())

    def test_unknown_settings_cannot_be_set_by_mistake(self):
        with self.assertRaises(KeyError):
            Settings(place()).set("colour", "#000000")


if __name__ == "__main__":
    unittest.main()
