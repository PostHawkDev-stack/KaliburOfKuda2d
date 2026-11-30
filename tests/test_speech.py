# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""From loudness to speaking (kalibur2d/speech.py). Needs nothing but Python."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401  (finds the KaliburOfKuda folder)
from kalibur2d.speech import FLOOR_DB, SILENCE_DB, SPAN_DB, SpeechGate, db_from_rms, level_from_db


class Speech(unittest.TestCase):
    def test_decibels(self):
        self.assertAlmostEqual(db_from_rms(1.0), 0.0)
        self.assertAlmostEqual(db_from_rms(0.1), -20.0)
        for nothing in (0, -1, float("nan")):
            self.assertEqual(db_from_rms(nothing), SILENCE_DB)

    def test_how_open_the_mouth_is(self):
        self.assertEqual(level_from_db(FLOOR_DB - 10), 0.0)
        self.assertEqual(level_from_db(FLOOR_DB + SPAN_DB / 2), 0.5)
        self.assertEqual(level_from_db(0.0), 1.0)
        self.assertEqual(level_from_db(None), 0.0)
        self.assertEqual(level_from_db(float("nan")), 0.0)

    def test_short_pauses_between_words_do_not_stop_the_speaking_look(self):
        gate = SpeechGate(threshold=0.1, hold=0.3)
        self.assertFalse(gate.update(0.0, 0.05))
        self.assertTrue(gate.update(0.1, 0.5), "loud enough: speaking at once")
        self.assertTrue(gate.update(0.3, 0.0), "a short pause: still speaking")
        self.assertTrue(gate.update(0.38, 0.0))
        self.assertFalse(gate.update(0.45, 0.0), "a longer pause: it stops")
        gate.update(0.5, 0.9)
        gate.reset()
        self.assertFalse(gate.speaking)


if __name__ == "__main__":
    unittest.main()
