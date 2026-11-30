# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""logs/kalibur.log: what happened, in plain words, with the time. Needs nothing but Python.

Safe to write from any thread. When the file passes about 2 MB it is kept as kalibur.old.log and a new one
starts, so it never grows without end. The newest lines are also kept in memory (`recent`).
"""
import os
import threading
import time
import traceback
from collections import deque
from pathlib import Path


class Logbook:
    def __init__(self, path, keep_bytes=2_000_000, clock=time.time):
        self.path = Path(path)
        self.keep_bytes = int(keep_bytes)
        self.clock = clock
        self.recent = deque(maxlen=200)
        self._lock = threading.Lock()

    def write(self, words):
        line = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.clock())) + "  " + str(words)
        with self._lock:
            self.recent.append(line)
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if self.path.is_file() and self.path.stat().st_size > self.keep_bytes:
                    os.replace(self.path, self.path.with_name(self.path.stem + ".old" + self.path.suffix))
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except OSError:
                pass                    # a log that cannot be written must never stop the program

    def problem(self, words, error=None):
        """A problem, with the technical details (if any) written under it for whoever helps you."""
        if error is not None:
            details = "".join(traceback.format_exception(type(error), error, error.__traceback__)).rstrip()
            words = f"{words}\n{details}"
        self.write("PROBLEM: " + words)
