# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The see-through window and Spout2 (kalibur2d_app/outputs), with a pretend Windows window and a pretend SpoutGL
(tests/support/fakeoutputs.py): what each is given and when, the edges, one thread for every Spout2 call, and
plain words when something is missing. Needs numpy. The Windows calls themselves (win32.py) can only be seen
on Windows: here they are only checked to say plainly that they need it."""
import os
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

try:
    import numpy as np
except ImportError:
    np = None

if np is not None:
    from support import fakeoutputs  # noqa: E402
    from kalibur2d_app.outputs import seethrough as S  # noqa: E402
    from kalibur2d_app.outputs import spout as P  # noqa: E402

NEEDS = "needs numpy"


def wait_for(test, seconds=3.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.01)
    return test()


def picture(w=40, h=30, seed=1):
    """A premultiplied BGRA picture with every alpha from clear to solid."""
    rng = np.random.default_rng(seed)
    straight = rng.integers(0, 256, (h, w, 3), dtype=np.uint16)
    alpha = rng.integers(0, 256, (h, w, 1), dtype=np.uint16)
    alpha[0, 0] = 0
    alpha[0, 1] = 255
    pre = (straight * alpha + 127) // 255
    return np.concatenate([pre, alpha], axis=2).astype(np.uint8), straight.astype(np.uint8), alpha[..., 0]


@unittest.skipUnless(np is not None, NEEDS)
class Edges(unittest.TestCase):
    def test_straight_colours_come_back_from_premultiplied_ones(self):
        pre, straight, alpha = picture(64, 64)
        back = P.straight_from_premultiplied(pre)
        self.assertTrue(np.array_equal(back[..., 3], pre[..., 3]), "alpha is kept")
        solid = alpha == 255
        self.assertTrue(np.array_equal(back[solid][:, :3], straight[solid]), "solid pixels are unchanged")
        clear = alpha == 0
        self.assertTrue(np.all(back[clear] == 0), "clear pixels are all zero")
        seen = alpha >= 32                              # below that, premultiplying itself loses the colour
        error = np.abs(back[..., :3].astype(int) - straight.astype(int))[seen]
        limit = (255.0 / alpha[seen])[:, None] / 2 + 1
        self.assertTrue(np.all(error <= limit), f"within rounding (worst {error.max()})")


@unittest.skipUnless(np is not None, NEEDS)
class SeeThrough(unittest.TestCase):
    def setUp(self):
        self.maker = fakeoutputs.Maker()
        self.closed, self.moved = [], []
        self.out = S.SeeThroughWindow(make=self.maker, on_close=lambda: self.closed.append(1),
                                      on_moved=lambda: self.moved.append(1), windows=True)

    def test_it_appears_with_its_first_picture_where_it_was(self):
        self.assertTrue(self.out.open(place=[300, 200], topmost=False))
        window = self.maker.made[0]
        self.assertFalse(window.shown, "nothing to show yet")
        self.assertFalse(window.topmost)
        pre, _, _ = picture()
        self.out.show(pre[:, ::-1])                     # not one row after another: it is made so
        self.assertEqual(window.events, ["frame", ("move", 300, 200), "show"])
        self.assertTrue(np.array_equal(window.frames[0], pre[:, ::-1]))
        self.out.show(pre)
        self.assertEqual(window.events[-1], "frame", "later pictures only replace the picture")
        self.assertEqual(self.out.words()[1], "good")

    def test_dragging_closing_and_on_top(self):
        self.out.open()
        self.out.show(picture()[0])
        window = self.maker.made[0]
        window.dragged_to(50, 60)
        self.assertEqual((self.moved, self.out.place()), ([1], [50, 60]))
        self.assertEqual(self.out.face_on_screen((10, 5)), (60, 65))
        self.out.set_topmost(False)
        self.assertFalse(window.topmost)
        window.alt_f4()
        self.assertFalse(self.out.visible)
        self.assertEqual(self.closed, [1], "the program is told, so the switch goes off")
        self.out.show(picture()[0])
        self.assertEqual(len(window.frames), 1, "nothing is shown while it is off")
        self.out.close()
        self.assertTrue(window.destroyed)

    def test_problems_are_said_plainly(self):
        out = S.SeeThroughWindow(make=fakeoutputs.Maker(fail=OSError("no room")), windows=True)
        self.assertFalse(out.open())
        self.assertIn("no room", out.words()[0])
        out = S.SeeThroughWindow(make=self.maker, windows=False)
        self.assertFalse(out.ready)
        self.assertFalse(out.open())
        self.assertIn("needs Windows", out.problem)

    @unittest.skipIf(os.name == "nt", "this is about other systems")
    def test_the_windows_parts_say_they_need_windows(self):
        from kalibur2d_app.outputs import win32
        for make in (win32.LayeredWindow, win32.HiddenGL):
            with self.assertRaises(OSError) as e:
                make()
            self.assertIn("needs Windows", str(e.exception))


@unittest.skipUnless(np is not None, NEEDS)
class Spout(unittest.TestCase):
    def setUp(self):
        self.card = fakeoutputs.PretendSpout()
        self.out = P.Spout2(loader=self.card.loader, make_gl=self.card.make_gl, installed=True, windows=True)
        self.addCleanup(self.out.close)

    def sent(self):
        return self.card.senders[-1].sent if self.card.senders else []

    def test_it_sends_the_newest_picture_on_one_thread_of_its_own(self):
        self.assertTrue(self.out.open())
        pre, _, _ = picture(40, 30)
        self.out.show(pre)
        self.assertTrue(wait_for(lambda: len(self.sent()) >= 1))
        got, w, h, fmt, invert, fbo = self.sent()[0]
        self.assertEqual((w, h, fmt, invert, fbo), (40, 30, P.GL_BGRA_EXT, False, 0))
        self.assertTrue(np.array_equal(got, pre), "premultiplied, as it is made")
        self.assertEqual(self.card.senders[0].name, "KaliburOfKuda")
        threads = {thread for _, thread in self.card.log}
        self.assertEqual(len(threads), 1, "OpenGL and every Spout2 call on the same thread")
        self.assertIsNot(threads.pop(), threading.current_thread(), "and not the window thread")
        self.assertTrue(wait_for(lambda: self.out.words()[1] == "good" or self.out.rate >= 0))
        self.out.close()
        what = [w for w, _ in self.card.log]
        self.assertEqual(what[-2:], ["released", "gl closed"], "let go of on its own thread")
        self.assertEqual(self.out.words()[0], "Off.")

    def test_the_picture_is_copied_the_engine_may_reuse_its_own(self):
        self.out.open()
        pre, _, _ = picture()
        keep = pre.copy()
        self.out.show(pre)
        pre[:] = 0                                      # the engine draws the next picture into the same memory
        self.assertTrue(wait_for(lambda: len(self.sent()) >= 1))
        self.assertTrue(np.array_equal(self.sent()[0][0], keep))

    def test_straight_colours_when_asked(self):
        self.out.set_straight(True)
        self.out.open()
        pre, _, _ = picture()
        self.out.show(pre)
        self.assertTrue(wait_for(lambda: len(self.sent()) >= 1))
        self.assertTrue(np.array_equal(self.sent()[0][0], P.straight_from_premultiplied(pre)))

    def test_many_pictures_quickly_the_newest_always_arrives(self):
        self.out.open()
        for i in range(50):
            frame = np.full((8, 8, 4), i, np.uint8)
            self.out.show(frame)
        self.assertTrue(wait_for(lambda: self.sent() and self.sent()[-1][0][0, 0, 0] == 49))
        self.assertLessEqual(len(self.sent()), 50)

    def test_a_new_name_restarts_it(self):
        self.out.open()
        self.out.rename("Hana")
        self.out.show(picture()[0])
        self.assertTrue(wait_for(lambda: len(self.sent()) >= 1))
        self.assertEqual(self.card.senders[-1].name, "Hana")
        self.assertTrue(self.card.senders[0].released)

    def test_problems_are_said_plainly(self):
        out = P.Spout2(installed=False, windows=True, python=r"C:\Python\python.exe")
        self.assertFalse(out.open())
        self.assertIn(r"C:\Python\python.exe -m pip install SpoutGL", out.problem)
        self.assertEqual(out.words()[1], "warn")
        self.assertIn("needs Windows", P.Spout2(installed=True, windows=False).problem)

        def no_gl():
            raise OSError("Windows could not start OpenGL for Spout2")
        out = P.Spout2(loader=self.card.loader, make_gl=no_gl, installed=True, windows=True)
        self.addCleanup(out.close)
        out.open()
        self.assertTrue(wait_for(lambda: out.state == "problem"))
        self.assertIn("could not start OpenGL", out.words()[0])

        refusing = fakeoutputs.PretendSpout(refuse=True)
        out = P.Spout2(loader=refusing.loader, make_gl=refusing.make_gl, installed=True, windows=True)
        self.addCleanup(out.close)
        out.open()
        for _ in range(40):
            out.show(picture()[0])
            time.sleep(0.005)
        self.assertTrue(wait_for(lambda: out.state == "problem"))
        self.assertIn("not taking the pictures", out.words()[0])


if __name__ == "__main__":
    unittest.main()
