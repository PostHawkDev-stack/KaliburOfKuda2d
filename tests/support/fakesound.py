# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A pretend sound card for the tests, with the parts of the soundcard package the microphone uses:
default_microphone(), all_microphones() and a microphone's recorder(samplerate, channels, blocksize), whose
record(numframes) gives rows of samples (one per channel) in real time, as a real microphone does.

Each pretend microphone plays a square wave, +a then -a, so its root-mean-square is exactly `loudness` (a), or
a sound of the test's own (`sound`: mono samples, played round and round).
The tests change `loudness`, make it fail (`broken`: the next record() raises it, as an unplugged microphone
does), or refuse one channel (`mono_refused`, as some microphones refuse a channel count they do not have).
Needs nothing but Python."""
import threading
import time


class _Recorder:
    def __init__(self, mic, samplerate, channels):
        self.mic, self.rate, self.channels = mic, int(samplerate), int(channels or mic.channels)
        self.done = 0
        self.start = None

    def __enter__(self):
        self.start = time.monotonic()
        with self.mic.lock:
            self.mic.opened += 1
        return self

    def __exit__(self, *exc):
        with self.mic.lock:
            self.mic.closed += 1
        return False

    def record(self, numframes=None):
        n = int(numframes or 480)
        due = self.start + (self.done + n) / self.rate
        wait = due - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        broken = self.mic.broken
        if broken is not None:
            raise broken
        sound = self.mic.sound
        if sound is not None:
            m = len(sound)
            rows = [[float(sound[(self.done + i) % m])] * self.channels for i in range(n)]
        else:
            a = float(self.mic.loudness)
            rows = [[a if (self.done + i) % 2 == 0 else -a] * self.channels for i in range(n)]
        self.done += n
        return rows


class Microphone:
    def __init__(self, name, loudness=0.0, channels=2):
        self.name = self.id = name
        self.loudness = loudness
        self.channels = channels
        self.broken = None              # an exception: record() and recorder() raise it while it is set
        self.sound = None               # mono samples to play round and round instead of the square wave
        self.mono_refused = False
        self.opened = self.closed = 0
        self.asked_channels = []
        self.lock = threading.Lock()

    def recorder(self, samplerate, channels=None, blocksize=None):
        self.asked_channels.append(channels)
        if self.broken is not None:
            raise self.broken
        if channels == 1 and self.mono_refused:
            raise RuntimeError("this microphone does not open with 1 channel")
        return _Recorder(self, samplerate, channels)


class SoundCard:
    """A pretend soundcard module: `mics` (a list) and `default` (one of them, or None)."""

    def __init__(self, *mics, default=0):
        self.mics = list(mics)
        self.default = self.mics[default] if self.mics and default is not None else None

    def default_microphone(self):
        return self.default

    def all_microphones(self, include_loopback=False):
        return list(self.mics)


def loader(card):
    """A loader for kalibur2d_app.inputs.microphone.Microphone that gives this pretend card."""
    return lambda: (card, "")


def missing(why="ModuleNotFoundError: No module named 'soundcard'"):
    return lambda: (None, why)
