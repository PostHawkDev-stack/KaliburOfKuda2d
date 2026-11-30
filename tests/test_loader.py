# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Opening rigs on their own thread (kalibur2d_app/loader.py), with a pretend opener. Needs nothing but Python."""
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401
from kalibur2d import RigError  # noqa: E402
from kalibur2d_app.loader import RigLoader  # noqa: E402


def wait_for(loader, seconds=5):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        result = loader.poll()
        if result is not None:
            return result
        time.sleep(0.005)
    return None


class Loader(unittest.TestCase):
    def test_it_opens_on_another_thread_and_gives_the_result_once(self):
        seen = {}

        def opener(folder, **options):
            seen["thread"] = threading.current_thread().name
            seen["options"] = options
            time.sleep(0.05)
            return f"avatar of {folder}"

        loader = RigLoader(opener)
        loader.start("rigs/hana", height=720)
        self.assertTrue(loader.busy)
        self.assertIsNone(loader.poll(), "not ready yet")
        result = wait_for(loader)
        self.assertEqual(result.avatar, "avatar of rigs/hana")
        self.assertEqual(result.problem, "")
        self.assertEqual(seen, {"thread": "kalibur-rig", "options": {"height": 720}})
        self.assertGreater(result.seconds, 0.04)
        self.assertFalse(loader.busy)
        self.assertIsNone(loader.poll(), "given once")

    def test_only_the_newest_request_counts(self):
        def opener(folder, **options):
            time.sleep(0.15 if folder == "old" else 0.02)
            return folder

        loader = RigLoader(opener)
        loader.start("old")
        loader.start("new")
        self.assertEqual(wait_for(loader).avatar, "new")
        time.sleep(0.2)
        self.assertIsNone(loader.poll(), "the older one, finishing later, is dropped")

    def test_problems_come_back_in_plain_words(self):
        def opener(folder, **options):
            if folder == "plain":
                raise RigError("There is no rig.json in the folder \"plain\".")
            if folder == "memory":
                raise MemoryError()
            raise ZeroDivisionError("division by zero")

        loader = RigLoader(opener)
        loader.start("plain")
        result = wait_for(loader)
        self.assertEqual(result.problem, "There is no rig.json in the folder \"plain\".")
        self.assertIsNone(result.avatar)
        loader.start("memory")
        self.assertIn("ran out of memory", wait_for(loader).problem)
        loader.start("odd")
        result = wait_for(loader)
        self.assertIn("Something unexpected went wrong (ZeroDivisionError", result.problem)
        self.assertIn("Traceback", result.details, "the details are kept for the log")


if __name__ == "__main__":
    unittest.main()
