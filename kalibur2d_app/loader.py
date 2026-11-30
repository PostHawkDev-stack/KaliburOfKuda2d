# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Opening a rig on its own thread, so the windows never freeze while it gets ready (Hana's takes about two
seconds). Needs nothing but Python (the opener it is given does the drawing work).

start() begins opening a rig; poll(), called from the window's timer, gives the result once it is there.
Only the newest request counts: if you choose another rig (or another size) while one is still opening, the
older result is dropped (and let go of). The thread never touches the windows.
"""
import queue
import threading
import time
import traceback

from kalibur2d.errors import RigError


class Result:
    __slots__ = ("job", "folder", "avatar", "problem", "details", "seconds")

    def __init__(self, job, folder, avatar=None, problem="", details="", seconds=0.0):
        self.job, self.folder, self.avatar = job, folder, avatar
        self.problem, self.details, self.seconds = problem, details, seconds


class RigLoader:
    def __init__(self, opener, clock=time.perf_counter):
        self.opener = opener            # opener(folder, **options) -> an Avatar, or RigError
        self.clock = clock
        self._job = 0
        self._busy = set()
        self._done = queue.Queue()
        self._lock = threading.Lock()

    @property
    def busy(self):
        with self._lock:
            return self._job in self._busy

    def start(self, folder, **options):
        with self._lock:
            self._job += 1
            job = self._job
            self._busy.add(job)
        threading.Thread(target=self._work, args=(job, str(folder), options), name="kalibur-rig", daemon=True).start()
        return job

    def _work(self, job, folder, options):
        started = self.clock()
        try:
            avatar = self.opener(folder, **options)
            result = Result(job, folder, avatar=avatar)
        except RigError as e:
            result = Result(job, folder, problem=str(e))
        except MemoryError:
            result = Result(job, folder, problem="The computer ran out of memory while opening it: try a smaller size.")
        except Exception as e:                      # anything else: said briefly, with details for the log
            result = Result(job, folder, problem=f"Something unexpected went wrong ({type(e).__name__}: {e}).",
                            details=traceback.format_exc())
        result.seconds = self.clock() - started
        with self._lock:
            self._busy.discard(job)
        self._done.put(result)

    def poll(self):
        """The newest request's result, once (None while it is still opening, or if nothing new came). An older
        request's avatar is let go of (it gives back its place on the graphics card)."""
        newest = None
        while True:
            try:
                result = self._done.get_nowait()
            except queue.Empty:
                break
            if result.job == self._job:
                newest = result
            else:
                _let_go(result.avatar)
        return newest


def _let_go(avatar):
    close = getattr(avatar, "close", None)
    if close is not None:
        try:
            close()
        except Exception:
            pass                                    # it was never shown: nothing to say
