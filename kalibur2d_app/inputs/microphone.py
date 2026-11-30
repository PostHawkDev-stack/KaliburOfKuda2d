# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Your microphone moves the mouth (stage 2).

The soundcard package (BSD licence, the one PostHawk already uses) only opens the microphone and hands over
its sound; everything after that is our own:

- A listening thread of its own opens the microphone (Windows' default one, or the one whose name holds the
  words you chose), 48 000 samples a second, one channel if it allows (otherwise what it has), and reads it
  10 ms (480 samples) at a time.
- Each piece's loudness: the root-mean-square of its samples (all channels together), in decibels
  (kalibur2d/speech.py: db_from_rms). The thread keeps the loudest piece since the program last asked: about
  three pieces fall between two pictures at 30 pictures a second, and keeping the loudest one means a short
  syllable is never missed.
- Each picture (poll): that loudness plus the sensitivity (in decibels, -20 to +20) gives how open the mouth
  is (speech.level_from_db), written to the "voice" dial; a SpeechGate writes "speaking".
- The same thread hears the vowels in each piece (kalibur2d/vowels.py, stage V3-7: about 0.25 ms of work for
  every 10 ms of sound), and each picture the last vowel heard is written to the "vowel_open" and "vowel_wide"
  dials, so the mouth takes its shape (unless "Vowel shapes" is switched off). Without numpy there are no
  vowels: the mouth opens with loudness alone.
- When nothing has come for half a second (the microphone was unplugged, or Windows gave it to another
  program), that counts as silence. The thread tries to open it again every 2 seconds and says why in plain
  words until it works.

Needs nothing but Python to import: soundcard is loaded when the microphone is switched on (or listed), and
numpy is used for the sums when it is there.

**Never on the window thread.** When soundcard is imported, it sets up Windows' COM (the system its sound calls
go through) in "multi-threaded" mode for the thread that imports it. Windows' folder chooser needs the window
thread in "single-threaded" mode, so after that it hung ("Choose rig folder..." froze the program, found on
your PC 2026-11-24). So soundcard is imported, and the microphones listed, on a short-lived thread of their
own (`elsewhere`), and listening happens on the Listener's thread.
"""
import math
import threading
import time
import warnings

from kalibur2d.dials import VOICE
from kalibur2d.speech import SpeechGate, db_from_rms, level_from_db

from . import Input

RATE = 48000                # samples a second
BLOCK = 480                 # samples a piece: 10 ms
QUIET_AFTER = 0.5           # seconds without sound from the microphone that count as silence
RETRY = 2.0                 # seconds between tries to open it again
BOOST_RANGE = (-20.0, 20.0)
DEFAULT_WORDS = "Windows' default microphone"
INSTALL = "{python} -m pip install soundcard"


class _SoundThread:
    """One thread, alive as long as the program, that does every soundcard job outside the Listener (loading
    it, listing the microphones). Keeping it alive keeps COM's multi-threaded mode alive, which the Listener's
    thread then uses too."""

    def __init__(self):
        self._lock = threading.Lock()
        self._jobs = None
        self._thread = None

    def run(self, job, wait):
        import queue
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                self._jobs = queue.Queue()
                self._thread = threading.Thread(target=self._work, args=(self._jobs,),
                                                name="KaliburOfKuda sound setup", daemon=True)
                self._thread.start()
            jobs = self._jobs
        box, done = {}, threading.Event()
        jobs.put((job, box, done))
        if not done.wait(wait):
            raise TimeoutError(f"Windows' sound system did not answer within {wait:g} seconds")
        if "error" in box:
            raise box["error"]
        return box["value"]

    @staticmethod
    def _work(jobs):
        while True:
            job, box, done = jobs.get()
            try:
                box["value"] = job()
            except BaseException as e:      # handed back to the caller
                box["error"] = e
            done.set()


_SOUND_THREAD = _SoundThread()


def elsewhere(job, wait=10.0):
    """Run job() on the sound thread and give back what it returns (or raise what it raised). Every
    soundcard call outside the Listener goes through this, so the window thread never touches COM."""
    if threading.current_thread() is _SOUND_THREAD._thread:
        return job()
    return _SOUND_THREAD.run(job, wait)


def join_com():
    """Windows: put this thread in COM's multi-threaded mode, as soundcard expects. Gives back a function that
    undoes it (does nothing elsewhere, or when it was not needed)."""
    import os
    if os.name != "nt":
        return lambda: None
    try:
        import ctypes
        ole32 = ctypes.windll.ole32
        hr = ole32.CoInitializeEx(None, 0)          # 0: multi-threaded
    except Exception:
        return lambda: None
    if hr in (0, 1):                                # S_OK, S_FALSE: each needs one CoUninitialize
        return ole32.CoUninitialize
    return lambda: None


def load_soundcard():
    """(the soundcard module, "") or (None, why not)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            import soundcard
        return soundcard, ""
    except Exception as e:                       # missing, or no sound system at all
        return None, f"{type(e).__name__}: {e}"


def rms_of(data):
    """The root-mean-square of a piece of sound: rows of samples (one per channel) or a plain list of samples,
    as numbers from -1 to 1. 0.0 for an empty piece."""
    try:
        import numpy as np
    except ImportError:
        np = None
    if np is not None:
        a = np.asarray(data, dtype=np.float64)
        if a.size == 0:
            return 0.0
        value = float(np.sqrt(np.mean(np.square(a))))
        return value if math.isfinite(value) else 0.0
    total = count = 0
    for row in data:
        for v in (row if isinstance(row, (list, tuple)) else (row,)):
            total += float(v) * float(v)
            count += 1
    return math.sqrt(total / count) if count else 0.0


def find_microphone(soundcard, choice=""):
    """The microphone whose name holds `choice` (any letter case), or Windows' default one when choice is ""."""
    choice = str(choice or "").strip()
    if choice:
        mics = list(soundcard.all_microphones())
        for mic in mics:
            if choice.lower() in str(mic.name).lower():
                return mic
        known = ", ".join(f"\"{m.name}\"" for m in mics) or "none"
        raise LookupError(f"no microphone has \"{choice}\" in its name (Windows has: {known})")
    mic = soundcard.default_microphone()
    if mic is None:
        raise LookupError("Windows has no default microphone (Sound settings, Input)")
    return mic


class Listener:
    """The listening thread. take(now) gives the loudest piece since the last take, in decibels, or None for
    silence (nothing heard for QUIET_AFTER seconds)."""

    def __init__(self, soundcard, choice="", retry=RETRY, clock=time.monotonic):
        self.sc, self.choice, self.retry, self.clock = soundcard, choice, float(retry), clock
        self._lock = threading.Lock()
        self._loudest = None            # decibels of the loudest piece since the last take
        self._recent = None             # decibels of the last piece (if no new piece came since the last take)
        self.last_heard = None          # when the last piece came (clock seconds)
        self.device = ""                # the microphone's name, once it is open
        self.problem = ""               # why it is not listening, in plain words ("" while it listens)
        self.opening = True
        self.pieces = 0
        self._vowel = None              # (open, wide, letter) of the last vowel heard
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="KaliburOfKuda microphone", daemon=True)

    def start(self):
        self.thread.start()
        return self

    def close(self, wait=2.0):
        self._stop.set()
        if self.thread.is_alive() and threading.current_thread() is not self.thread:
            self.thread.join(wait)

    @property
    def alive(self):
        return self.thread.is_alive()

    def take(self, now=None):
        now = self.clock() if now is None else now
        with self._lock:
            db, self._loudest = self._loudest, None
            heard, recent = self.last_heard, self._recent
        if heard is None or now - heard > QUIET_AFTER:
            return None
        return db if db is not None else recent

    def take_vowel(self):
        """(open, wide, letter) of the last vowel heard, or None before the first one."""
        with self._lock:
            return self._vowel

    def _hear_vowel(self, ear, data):
        """Give the ear this piece of sound (its channels mixed). False if the ear failed (it is then left out)."""
        try:
            import numpy as np
            a = np.asarray(data, dtype=np.float64)
            ear.hear(a.mean(axis=1) if a.ndim == 2 else a.ravel())
        except Exception:
            return False
        if ear.heard:
            with self._lock:
                self._vowel = (float(ear.open), float(ear.wide), ear.letter)
        return True

    @staticmethod
    def _make_ear():
        """An ear for vowels at the microphone's rate, or None without numpy (then loudness alone)."""
        try:
            from kalibur2d.vowels import VowelEar
            return VowelEar(RATE)
        except Exception:
            return None

    def _heard(self, db):
        with self._lock:
            self._loudest = db if self._loudest is None else max(self._loudest, db)
            self._recent = db
            self.last_heard = self.clock()
            self.pieces += 1

    def _open(self, mic):
        """The microphone's recorder, entered: one channel if it allows, otherwise its own number of them."""
        for channels in (1, None):
            try:
                recorder = mic.recorder(samplerate=RATE, channels=channels, blocksize=BLOCK)
                recorder.__enter__()
                return recorder
            except Exception:
                if channels is None:
                    raise

    def _run(self):
        leave = join_com()
        try:
            self._listen()
        finally:
            leave()

    def _listen(self):
        warnings.filterwarnings("ignore", module="soundcard")      # it warns about every small gap in the sound
        while not self._stop.is_set():
            self.opening = True
            try:
                mic = find_microphone(self.sc, self.choice)
                recorder = self._open(mic)
                try:
                    self.device, self.problem, self.opening = str(mic.name), "", False
                    ear = self._make_ear()
                    while not self._stop.is_set():
                        data = recorder.record(numframes=BLOCK)
                        self._heard(db_from_rms(rms_of(data)))
                        if ear is not None and not self._hear_vowel(ear, data):
                            ear = None
                finally:
                    try:
                        recorder.__exit__(None, None, None)
                    except Exception:
                        pass
            except Exception as e:
                if self._stop.is_set():
                    break
                self.opening = False
                why = str(e) if isinstance(e, LookupError) else f"{type(e).__name__}: {e}"
                self.problem = f"The microphone is not listening ({why}). Trying again every {self.retry:g} seconds."
                self._stop.wait(self.retry)


class Microphone(Input):
    """Writes the "voice" and "speaking" dials from your microphone while it is switched on."""

    name = "mic"
    label = "Your microphone"

    def __init__(self, loader=load_soundcard, priority=VOICE, retry=RETRY, python="python"):
        self._loader = loader
        self._tried = False
        self.sc = None
        self.missing = ""                   # why soundcard could not be loaded
        self.priority = priority
        self.retry = retry
        self.python = python                # for the words that say how to add soundcard
        self.enabled = False
        self.choice = ""                    # words from the microphone's name; "" is Windows' default
        self.boost = 0.0                    # the sensitivity, in decibels
        self.gate = SpeechGate()
        self.listener = None
        self.level = 0.0                    # how open the mouth was asked to be at the last picture (for the meter)
        self.speaking = False
        self.vowels = True                  # mouth shapes from the vowels it hears
        self.vowel = None                   # the last vowel heard (a letter), for the control window

    # ---- soundcard
    def _load(self):
        if not self._tried:
            self._tried = True
            try:
                self.sc, self.missing = elsewhere(self._loader)
            except Exception as e:
                self.sc, self.missing = None, f"{type(e).__name__}: {e}"
        return self.sc

    @property
    def ready(self):
        return self._load() is not None

    @property
    def problem(self):
        if self._load() is None:
            return ("The soundcard package is missing in this Python, so the microphone cannot be heard. "
                    f"To add it, in a Command Prompt:  {INSTALL.format(python=self.python)}")
        return ""

    def names(self):
        """The names of the microphones Windows has now ([] if they cannot be listed)."""
        if self._load() is None:
            return []
        try:
            return elsewhere(lambda: [str(m.name) for m in self.sc.all_microphones()])
        except Exception:
            return []

    # ---- switching on and off
    def turn_on(self):
        """Start listening. False (with `problem` saying why) if soundcard is missing."""
        if self._load() is None:
            self.enabled = False
            return False
        self.enabled = True
        if self.listener is None:
            self.gate.reset()
            self.listener = Listener(self.sc, self.choice, retry=self.retry).start()
        return True

    def turn_off(self, dials=None):
        self.enabled = False
        self._close_listener()
        self.level, self.speaking, self.vowel = 0.0, False, None
        self.gate.reset()
        if dials is not None:
            self.stop(dials)

    def use(self, choice):
        """Listen to the microphone whose name holds `choice` ("" for Windows' default) from now on."""
        self.choice = str(choice or "")
        if self.listener is not None:
            self._close_listener()
            self.turn_on()

    def set_vowels(self, on, dials=None):
        """Mouth shapes from the vowels it hears, or not (then the mouth opens with loudness alone)."""
        self.vowels = bool(on)
        if not self.vowels:
            self.vowel = None
            if dials is not None:
                dials.release("vowel_open", self.name)
                dials.release("vowel_wide", self.name)

    def set_boost(self, db):
        db = float(db)
        self.boost = min(max(db if math.isfinite(db) else 0.0, BOOST_RANGE[0]), BOOST_RANGE[1])

    def close(self):
        self._close_listener()

    def _close_listener(self):
        listener, self.listener = self.listener, None
        if listener is not None:
            listener.close()

    # ---- each picture
    def poll(self, now, dials):
        if self.listener is None:
            return
        db = self.listener.take()
        self.level = 0.0 if db is None else level_from_db(db + self.boost)
        self.speaking = self.gate.update(now, self.level)
        dials.write("voice", self.level, by=self.name, priority=self.priority)
        dials.write("speaking", 1.0 if self.speaking else 0.0, by=self.name, priority=self.priority)
        heard = self.listener.take_vowel() if self.vowels else None
        if heard is not None:
            open_, wide, self.vowel = heard
            dials.write("vowel_open", open_, by=self.name, priority=self.priority)
            dials.write("vowel_wide", wide, by=self.name, priority=self.priority)

    # ---- words for the control window: (text, colour)
    def chosen_words(self):
        return f"\"{self.choice}\"" if self.choice else DEFAULT_WORDS

    def words(self):
        if self._load() is None:
            return self.problem, "warn"
        if not self.enabled or self.listener is None:
            return "Off. Switch \"Listen\" on and the mouth moves when you speak.", "soft"
        listener = self.listener
        if listener.problem:
            return listener.problem, "bad"
        if listener.opening:
            return f"Opening {self.chosen_words()}...", "soft"
        if self.speaking:
            vowel = f" (\"{self.vowel}\")" if self.vowels and self.vowel else ""
            return f"Listening to \"{listener.device}\": hearing you{vowel}.", "good"
        return f"Listening to \"{listener.device}\".", "good"
