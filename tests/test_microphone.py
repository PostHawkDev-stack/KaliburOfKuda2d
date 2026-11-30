# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Your microphone moves the mouth (kalibur2d_app/inputs/microphone.py), with a pretend sound card
(tests/support/fakesound.py): how loud, which microphone, sensitivity, silence, unplugging and plugging back in,
and a Python without the soundcard package. Needs nothing but Python."""
import io
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401
from support import fakesound  # noqa: E402
from kalibur2d import STANDARD_DIALS, DialBoard  # noqa: E402
from kalibur2d.speech import level_from_db  # noqa: E402
from kalibur2d_app.inputs import microphone as M  # noqa: E402
from kalibur2d_app.inputs.pretend_voice import PretendVoice  # noqa: E402
from kalibur2d_app import main as main_module  # noqa: E402


def wait_for(test, seconds=3.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.01)
    return test()


class Sums(unittest.TestCase):
    def test_the_loudness_of_a_piece(self):
        self.assertAlmostEqual(M.rms_of([[0.5, 0.5], [-0.5, -0.5]]), 0.5)
        self.assertAlmostEqual(M.rms_of([0.3, -0.3, 0.3, -0.3]), 0.3)
        self.assertAlmostEqual(M.rms_of([[1.0], [0.0]]), 0.70710678, places=6)
        self.assertEqual(M.rms_of([]), 0.0)


class Choosing(unittest.TestCase):
    def setUp(self):
        self.usb = fakesound.Microphone("USB Microphone (Blue Yeti)")
        self.cam = fakesound.Microphone("Webcam Microphone (HD Pro)")
        self.card = fakesound.SoundCard(self.usb, self.cam, default=1)

    def test_windows_default_one_or_the_one_whose_name_holds_the_words(self):
        self.assertIs(M.find_microphone(self.card), self.cam)
        self.assertIs(M.find_microphone(self.card, "blue yeti"), self.usb, "any letter case")
        with self.assertRaises(LookupError) as e:
            M.find_microphone(self.card, "studio")
        self.assertIn("\"USB Microphone (Blue Yeti)\"", str(e.exception), "it names the ones Windows has")
        with self.assertRaises(LookupError):
            M.find_microphone(fakesound.SoundCard(), "")

    def test_the_list_for_the_control_window_and_for_dash_dash_mics(self):
        mic = M.Microphone(loader=fakesound.loader(self.card))
        self.assertEqual(mic.names(), ["USB Microphone (Blue Yeti)", "Webcam Microphone (HD Pro)"])
        out = io.StringIO()
        self.assertEqual(main_module.list_mics(fakesound.loader(self.card), out), 0)
        self.assertIn("Webcam Microphone (HD Pro)   <- Windows' default microphone", out.getvalue())
        out = io.StringIO()
        self.assertEqual(main_module.list_mics(fakesound.missing(), out), 1)
        self.assertIn("-m pip install soundcard", out.getvalue())


class Listening(unittest.TestCase):
    def setUp(self):
        self.mic = fakesound.Microphone("Pretend microphone", loudness=0.01)       # -40 dB
        self.card = fakesound.SoundCard(self.mic)
        self.input = M.Microphone(loader=fakesound.loader(self.card), retry=0.2)
        self.addCleanup(self.input.close)
        self.dials = DialBoard(STANDARD_DIALS)

    def poll(self):
        self.input.poll(time.monotonic(), self.dials)
        return self.dials.value("voice")

    def test_loudness_opens_the_mouth_and_counts_as_speaking(self):
        self.assertTrue(self.input.turn_on())
        self.assertTrue(wait_for(lambda: self.poll() > 0), "it hears the microphone")
        self.assertAlmostEqual(self.dials.value("voice"), level_from_db(-40.0), places=3)
        self.assertEqual(self.dials.value("speaking"), 1.0)
        self.assertEqual([w[0] for w in self.dials.writers("voice")], ["mic"])
        self.assertIn("Listening to \"Pretend microphone\"", self.input.words()[0])
        self.assertEqual(self.mic.asked_channels[0], 1, "one channel is enough")

    def test_the_sensitivity_shifts_it_in_decibels(self):
        self.input.set_boost(6)
        self.input.turn_on()
        self.assertTrue(wait_for(lambda: self.poll() > 0))
        self.assertAlmostEqual(self.dials.value("voice"), level_from_db(-34.0), places=3)
        self.input.set_boost(99)
        self.assertEqual(self.input.boost, 20.0, "kept in its range")

    def test_a_short_loud_moment_between_two_pictures_is_not_missed(self):
        self.input.turn_on()
        self.assertTrue(wait_for(lambda: self.poll() > 0))
        self.mic.loudness = 0.1                             # -20 dB for about 30 ms only
        time.sleep(0.03)
        self.mic.loudness = 0.0
        time.sleep(0.03)
        self.assertEqual(self.poll(), 1.0, "the loudest piece since the last picture counts")
        self.assertEqual(self.poll(), 0.0, "and then it is quiet")

    def test_quiet_lets_the_speaking_look_go_after_the_hold(self):
        self.mic.loudness = 0.0
        self.input.turn_on()
        self.assertTrue(wait_for(lambda: self.input.listener.pieces > 3))
        self.poll()
        self.assertEqual(self.dials.value("speaking"), 0.0)

    def test_a_microphone_that_will_not_open_with_one_channel_opens_with_its_own(self):
        self.mic.mono_refused = True
        self.input.turn_on()
        self.assertTrue(wait_for(lambda: self.poll() > 0))
        self.assertEqual(self.mic.asked_channels[:2], [1, None])

    def test_unplugged_it_goes_quiet_says_why_and_comes_back_when_plugged_in(self):
        self.input.turn_on()
        self.assertTrue(wait_for(lambda: self.poll() > 0))
        self.mic.broken = OSError("the device was removed")
        self.assertTrue(wait_for(lambda: bool(self.input.listener.problem)))
        text, colour = self.input.words()
        self.assertIn("the device was removed", text)
        self.assertIn("Trying again", text)
        self.assertEqual(colour, "bad")
        time.sleep(M.QUIET_AFTER + 0.05)
        self.assertEqual(self.poll(), 0.0, "silence while nothing comes")
        self.mic.broken = None
        self.assertTrue(wait_for(lambda: self.poll() > 0, 3.0), "listening again once it is back")
        self.assertEqual(self.input.listener.problem, "")
        self.assertGreaterEqual(self.mic.opened, 2)

    def test_another_microphone_can_be_chosen_while_listening(self):
        other = fakesound.Microphone("Headset microphone", loudness=0.1)
        self.card.mics.append(other)
        self.input.turn_on()
        self.assertTrue(wait_for(lambda: self.poll() > 0))
        self.input.use("headset")
        self.assertTrue(wait_for(lambda: self.poll() == 1.0), "the louder one is heard now")
        self.assertEqual(self.input.listener.device, "Headset microphone")
        self.assertEqual(self.mic.opened, self.mic.closed, "the first one was let go")
        self.input.use("not plugged in")
        self.assertTrue(wait_for(lambda: bool(self.input.listener.problem)))
        self.assertIn("no microphone has \"not plugged in\"", self.input.words()[0])

    def test_switching_off_stops_the_thread_and_frees_the_dials(self):
        self.input.turn_on()
        listener = self.input.listener
        self.assertTrue(wait_for(lambda: self.poll() > 0))
        self.input.turn_off(self.dials)
        self.assertFalse(listener.alive)
        self.assertEqual(self.mic.opened, self.mic.closed)
        self.assertEqual(self.dials.writers("voice") + self.dials.writers("speaking"), [])
        self.assertEqual(self.input.level, 0.0)
        self.assertIn("Off", self.input.words()[0])

    def test_test_talking_counts_over_the_microphone_while_it_talks(self):
        self.mic.loudness = 0.0
        self.input.turn_on()
        self.assertTrue(wait_for(lambda: self.input.listener.pieces > 3))
        pretend = PretendVoice(seed=4)
        start = time.monotonic()
        pretend.start(start, seconds=1.0)
        heard = 0.0
        while time.monotonic() - start < 0.8:
            now = time.monotonic()
            self.input.poll(now, self.dials)                 # the app's order: the microphone, then the pretend voice
            pretend.poll(now, self.dials)
            heard = max(heard, self.dials.value("voice"))
            time.sleep(0.02)
        self.assertGreater(heard, 0.3, "the pretend voice is heard although the microphone is quiet")


class NotOnTheWindowThread(unittest.TestCase):
    def test_soundcard_is_loaded_and_listed_on_threads_of_its_own(self):
        """Importing soundcard sets up Windows' COM for the importing thread in a way that hangs the folder
        chooser on the window thread (found on a real PC). So nothing of it may run on the calling thread."""
        here = threading.current_thread()
        seen = []
        card = fakesound.SoundCard(fakesound.Microphone("Pretend microphone", loudness=0.01))
        listing = card.all_microphones
        card.all_microphones = lambda *a, **k: (seen.append(("list", threading.current_thread())), listing())[1]
        loader = lambda: (seen.append(("load", threading.current_thread())), (card, ""))[1]    # noqa: E731
        mic = M.Microphone(loader=loader)
        self.addCleanup(mic.close)
        self.assertTrue(mic.ready)
        self.assertEqual(mic.names(), ["Pretend microphone"])
        mic.turn_on()
        self.assertTrue(wait_for(lambda: mic.listener.device != ""))
        self.assertEqual([what for what, _ in seen], ["load", "list"])
        for what, thread in seen:
            self.assertIsNot(thread, here, what)
        self.assertIsNot(mic.listener.thread, here)

    def test_a_problem_on_the_other_thread_comes_back(self):
        with self.assertRaises(ZeroDivisionError):
            M.elsewhere(lambda: 1 / 0)
        self.assertEqual(M.elsewhere(lambda: 42), 42)
        mic = M.Microphone(loader=lambda: 1 / 0)
        self.assertFalse(mic.ready)
        self.assertIn("ZeroDivisionError", mic.missing)


class WithoutSoundcard(unittest.TestCase):
    def test_it_says_how_to_add_the_package_and_stays_off(self):
        mic = M.Microphone(loader=fakesound.missing(), python=r"C:\Python\python.exe")
        self.assertFalse(mic.ready)
        self.assertFalse(mic.turn_on())
        self.assertFalse(mic.enabled)
        self.assertIn(r"C:\Python\python.exe -m pip install soundcard", mic.problem)
        self.assertEqual(mic.words()[1], "warn")
        self.assertEqual(mic.names(), [])
        dials = DialBoard(STANDARD_DIALS)
        mic.poll(0.0, dials)
        self.assertEqual(dials.writers("voice"), [])


if __name__ == "__main__":
    unittest.main()
