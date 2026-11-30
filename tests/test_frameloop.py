# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A steady picture rate (kalibur2d_app/frameloop.py), driven by a pretend clock and a pretend timer.
Needs nothing but Python."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401
from kalibur2d_app.frameloop import FrameLoop  # noqa: E402


class Pretend:
    """A pretend clock and timer: run() fires the next timer and moves the clock to it."""

    def __init__(self):
        self.now = 10.0
        self.timers = {}
        self.ids = 0
        self.work = 0.0                 # how long each tick takes

    def clock(self):
        return self.now

    def schedule(self, ms, func):
        self.ids += 1
        self.timers[self.ids] = (self.now + ms / 1000.0, func)
        return self.ids

    def cancel(self, timer):
        self.timers.pop(timer, None)

    def run(self, n=1):
        for _ in range(n):
            if not self.timers:
                return
            key = min(self.timers, key=lambda k: self.timers[k][0])
            due, func = self.timers.pop(key)
            self.now = max(self.now, due)
            func()


class Loop(unittest.TestCase):
    def make(self, fps=30):
        p = Pretend()
        dts = []

        def tick(dt):
            dts.append(dt)
            p.now += p.work

        loop = FrameLoop(p.schedule, p.cancel, tick, fps=fps, clock=p.clock)
        return p, loop, dts

    def test_pictures_come_at_the_rate_asked(self):
        p, loop, dts = self.make(30)
        loop.start()
        p.run(91)
        self.assertEqual(len(dts), 91)
        self.assertAlmostEqual(sum(dts[1:]) / 90, 1 / 30, delta=0.001)
        self.assertAlmostEqual(loop.rate, 30, delta=1.5)

    def test_a_slow_picture_makes_the_next_come_sooner(self):
        p, loop, dts = self.make(30)
        p.work = 0.020                  # each picture takes 20 ms of the 33 ms
        loop.start()
        p.run(61)
        self.assertAlmostEqual(sum(dts[1:]) / 60, 1 / 30, delta=0.002, msg="the rate holds")
        self.assertAlmostEqual(loop.busy_ms, 20.0, delta=0.5)

    def test_far_behind_it_starts_again_from_now_instead_of_rushing(self):
        p, loop, dts = self.make(30)
        loop.start()
        p.run(5)
        p.work = 0.5                    # the computer was busy for half a second
        p.run(1)
        p.work = 0.0
        p.run(3)
        self.assertGreaterEqual(dts[-3], 1 / 30 - 0.002, "no burst of pictures to catch up")

    def test_a_new_rate_and_stopping(self):
        p, loop, dts = self.make(30)
        loop.start()
        p.run(3)
        loop.set_fps(60)
        p.run(31)
        self.assertAlmostEqual(dts[-1], 1 / 60, delta=0.002)
        loop.stop()
        self.assertEqual(p.timers, {}, "its timer is cancelled")
        p.run(5)
        self.assertEqual(len(dts), 34)
        loop.set_fps(0)
        self.assertEqual(loop.fps, 1)

    def test_a_tick_that_fails_does_not_stop_the_pictures(self):
        p, loop, dts = self.make(30)
        calls = []

        def tick(dt):
            calls.append(dt)
            if len(calls) == 2:
                raise RuntimeError("drawing went wrong once")

        loop.tick = tick
        loop.start()
        p.run(1)
        with self.assertRaises(RuntimeError):
            p.run(1)
        p.run(2)
        self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
