# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""From loudness to "is it speaking?". Needs nothing but Python.

Three small rules of our own:
- db_from_rms: how strong a stretch of sound is (its root-mean-square, 0 to 1) in decibels below full scale
  (0 dB is the loudest a sound card can give; quiet rooms are around -60 dB).
- level_from_db: a sound level in decibels -> how open the mouth is, 0 to 1: shut below FLOOR_DB, wide open
  from FLOOR_DB + SPAN_DB, in a straight line between. These numbers are the ones PostHawk's Studio has used
  for KaliburOfKuda since 2026-11-20.
- SpeechGate: loudness above its threshold counts as speaking at once; after it drops, it still counts for
  `hold` seconds, so the short pauses between words do not switch the speaking look off and on.
"""
import math

FLOOR_DB, SPAN_DB = -52.0, 30.0
SILENCE_DB = -120.0             # what "no sound at all" is called, instead of minus infinity


def db_from_rms(rms):
    rms = float(rms)
    if not math.isfinite(rms) or rms <= 0:
        return SILENCE_DB
    return max(SILENCE_DB, 20.0 * math.log10(rms))


def level_from_db(db, floor=FLOOR_DB, span=SPAN_DB):
    if db is None:
        return 0.0
    db = float(db)
    if not math.isfinite(db):
        return 0.0
    return min(max((db - floor) / span, 0.0), 1.0)


class SpeechGate:
    """Is it speaking? update(now, level) with the time in seconds and the loudness (0 to 1)."""

    def __init__(self, threshold=0.08, hold=0.35):
        self.threshold = float(threshold)
        self.hold = float(hold)
        self.speaking = False
        self._heard = None              # when the loudness was last above the threshold

    def update(self, now, level):
        if level >= self.threshold:
            self._heard = now
        self.speaking = self._heard is not None and now - self._heard <= self.hold
        return self.speaking

    def reset(self):
        self.speaking = False
        self._heard = None
