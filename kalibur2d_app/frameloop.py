# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A steady picture rate on the window toolkit's timer. Needs nothing but Python.

Each picture is due one period (1 / fps seconds) after the one before. When a picture is late the next comes
sooner, so the rate holds; when the program falls far behind (more than two periods: the computer was busy),
it starts counting again from now instead of rushing to catch up. tick(dt) gets the real time since the last
picture, so motion keeps its speed even when pictures are dropped.

schedule(ms, func) and cancel(id) are the toolkit's `after` and `after_cancel` (anything alike works, which
is how the tests drive it with a pretend clock).
"""
import time


class FrameLoop:
    def __init__(self, schedule, cancel, tick, fps=30, clock=time.perf_counter):
        self.schedule, self.cancel, self.tick = schedule, cancel, tick
        self.clock = clock
        self.fps = 30
        self.set_fps(fps)
        self.running = False
        self._timer = None
        self._last = self._due = 0.0
        # what happened over about the last second
        self.rate = 0.0                 # pictures a second
        self.busy_ms = 0.0              # how long tick took, on average
        self._count = 0
        self._spent = 0.0
        self._since = None

    def set_fps(self, fps):
        self.fps = min(max(int(fps), 1), 240)

    def start(self):
        if self.running:
            return
        self.running = True
        now = self.clock()
        self._last = self._due = now
        self._since = now
        self._count, self._spent = 0, 0.0
        self._timer = self.schedule(1, self._run)

    def stop(self):
        self.running = False
        if self._timer is not None:
            try:
                self.cancel(self._timer)
            except Exception:
                pass                    # the window may already be gone
            self._timer = None

    def _run(self):
        self._timer = None
        if not self.running:
            return
        now = self.clock()
        dt = max(0.0, now - self._last)
        self._last = now
        try:
            self.tick(dt)
        finally:
            done = self.clock()
            self._measure(done, done - now)
            if self.running:
                period = 1.0 / self.fps
                self._due += period
                if done - self._due > 2 * period or self._due - done > 2 * period:
                    self._due = done + period                   # far behind (or the clock jumped): start again
                delay = max(1, int(round((self._due - done) * 1000)))
                self._timer = self.schedule(delay, self._run)

    def _measure(self, now, spent):
        self._count += 1
        self._spent += spent
        elapsed = now - self._since
        if elapsed >= 1.0:
            self.rate = self._count / elapsed
            self.busy_ms = 1000.0 * self._spent / self._count
            self._since, self._count, self._spent = now, 0, 0.0
