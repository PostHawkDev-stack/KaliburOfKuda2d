# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Rig2D (kalibur2d/rig.py): rig.json read, checked and written. Needs nothing but Python."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401

from kalibur2d import rig as rigs  # noqa: E402
from kalibur2d.errors import RigError  # noqa: E402

GOOD = {
    "format": "Rig2D", "version": 1, "name": "Made up", "canvas": [200, 300], "sheet": "sheet.png",
    "head": {"pivot": [100, 150], "width": 80, "centre": [100, 110], "size": [45, 60]},
    "body": {"collar": [100, 180], "base": [100, 300]},
    "sways": [{"name": "hair", "from": 150, "to": 280, "reach": 8, "quick": 6, "settle": 0.3}],
    "parts": [{"name": "body", "order": 1, "from": [0, 0, 50, 60], "at": [70, 170], "carry": "neck"},
              {"name": "face", "order": 2, "from": [60, 0, 40, 40], "at": [80, 90], "carry": "head", "shell": 1},
              {"name": "lid_l", "order": 3, "from": [0, 70, 10, 6], "at": [85, 105], "carry": "head", "shell": 1},
              {"name": "mouth", "order": 4, "from": [20, 70, 12, 4], "at": [94, 135], "carry": "head", "shell": 1},
              {"name": "hair", "order": 5, "from": [0, 100, 90, 120], "at": [55, 60], "carry": "hang", "sway": "hair"}],
    "eyes": [{"side": "l", "lid": "lid_l", "span": [85, 95], "top": [105, 104, 105], "close": [110, 111, 110],
              "reach": [2, 1]}],
    "brows": [],
    "mouth": {"closed": "mouth", "shapes": {}, "line": 137, "centre": 100, "open_at": 0.12, "jaw": 2},
    "credits": ["A made-up rig."],
}


def changed(**fields):
    data = copy.deepcopy(GOOD)
    data.update(fields)
    return data


class Reading(unittest.TestCase):
    def test_a_good_rig_is_read_and_written_back_the_same(self):
        rig = rigs.check(GOOD)
        self.assertEqual((rig.name, rig.canvas, len(rig.parts)), ("Made up", (200, 300), 5))
        self.assertEqual(rig.part("hair").sway, "hair")
        again = rigs.check(rig.as_json())
        self.assertEqual(again.as_json(), rig.as_json())
        folder = Path(tempfile.mkdtemp())
        (folder / "sheet.png").write_bytes(b"x")
        rigs.write(rig, folder)
        self.assertEqual(rigs.read(folder).as_json(), rig.as_json())
        self.assertFalse((folder / "rig.json.part").exists())

    def test_what_is_wrong_is_said_in_plain_words(self):
        cases = [
            (changed(format="RigV4"), "not a Rig2D rig"),
            (changed(version=99), "newer KaliburOfKuda"),
            (changed(name=""), '"name"'),
            (changed(canvas=[0, 10]), "canvas"),
            (changed(parts=[]), "at least one"),
            (changed(parts=GOOD["parts"] + [dict(GOOD["parts"][0])]), 'both called "body"'),
            (changed(parts=[dict(GOOD["parts"][0], carry="wing")]), "carry"),
            (changed(parts=[dict(GOOD["parts"][0], sway="tail")]), "not one of this rig's sways"),
            (changed(eyes=[dict(GOOD["eyes"][0], lid="nope")]), 'has not got'),
            (changed(eyes=[dict(GOOD["eyes"][0], top=[1, 2])]), "same number of places"),
            (changed(mouth=dict(GOOD["mouth"], shapes={"x": "mouth"})), "vowels"),
            (changed(sways=[dict(GOOD["sways"][0], to=150)]), "a pixel apart"),
            (changed(sheet="../elsewhere.png"), "own folder"),
        ]
        for data, words in cases:
            with self.assertRaises(RigError) as caught:
                rigs.check(data)
            self.assertIn(words, str(caught.exception))

    def test_a_folder_that_is_not_a_rig_says_so(self):
        folder = Path(tempfile.mkdtemp())
        with self.assertRaises(RigError) as caught:
            rigs.read(folder)
        self.assertIn("no rig.json", str(caught.exception))
        (folder / "rig.json").write_text("{not json", encoding="utf-8")
        with self.assertRaises(RigError) as caught:
            rigs.read(folder)
        self.assertIn("damaged", str(caught.exception))
        (folder / "rig.json").write_text(json.dumps(GOOD), encoding="utf-8")
        with self.assertRaises(RigError) as caught:
            rigs.read(folder)
        self.assertIn("sheet.png, is missing", str(caught.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
