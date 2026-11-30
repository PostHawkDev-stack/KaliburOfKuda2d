# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""llama-server, the program that runs the secretary: started, asked and stopped. Needs nothing but Python.

llama-server is part of llama.cpp (MIT licence), a program you download yourself; KaliburForge only starts it,
on this computer alone (127.0.0.1), with a key made up afresh each time, and talks to it the way any program
talks to such a server (a "chat completions" request). Nothing goes to the internet.

- start(): the program is started with the model (a .gguf file) and, for a model that reads pictures, its
  vision file (--mmproj). It is ready when its /health page says so; loading a model takes from a few seconds
  to a minute or two. If it stops instead, the last lines it wrote are given as the reason.
- Which card: the card's number is handed over as CUDA_VISIBLE_DEVICES, with cards counted in PCI bus order
  (the order nvidia-smi lists them in). No card: the processor runs it (slower).
- ask(): one question, with pictures if wanted, and optionally the shape the answer must have (a JSON schema):
  llama-server then cannot answer in any other shape.
- On Windows the program is tied to KaliburForge (a "job object"), so it is closed even if the Forge is not
  closed properly, and no model is left sitting in the card's memory.
"""
import base64
import json
import os
import secrets
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from .errors import ForgeError

READY_WAIT = 300.0
ANSWER_WAIT = 600.0


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def tie_to_this_program(process):
    """On Windows, have the system close `process` when this program ends, however it ends. True if tied."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)

        class Basic(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                        ("SchedulingClass", wintypes.DWORD)]

        class Counters(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ("a", "b", "c", "d", "e", "f")]

        class Extended(ctypes.Structure):
            _fields_ = [("Basic", Basic), ("Io", Counters), ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                        ("PeakJobMemoryUsed", ctypes.c_size_t)]

        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        job = k.CreateJobObjectW(None, None)
        if not job:
            return False
        info = Extended()
        info.Basic.LimitFlags = 0x2000                      # close everything in the job when the job is let go
        if not k.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
            return False
        if not k.AssignProcessToJobObject(job, wintypes.HANDLE(int(process._handle))):
            return False
        _JOBS.append(job)                                   # kept for as long as this program runs
        return True
    except Exception:
        return False


_JOBS = []


def let_go_of_pipes(process, reader=None):
    """Close an ended program's pipes, once whoever was reading them has read to the end."""
    if reader is not None and reader is not threading.current_thread():
        reader.join(timeout=3)
    for pipe in (process.stdin, process.stdout, process.stderr):
        try:
            if pipe is not None:
                pipe.close()
        except (OSError, ValueError):
            pass


def picture_part(path):
    """A picture file as the part of a question that carries it."""
    path = Path(path)
    kind = "jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "webp" if path.suffix.lower() == ".webp" else "png"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": f"data:image/{kind};base64,{data}"}}


class Server:
    """One llama-server with one model. exe: llama-server's program file. model, vision: the .gguf files."""

    def __init__(self, exe, model, vision=None, card=None, context=8192, log=None, name="secretary", extra=(),
                 popen=subprocess.Popen):
        self.exe, self.model = Path(exe), Path(model)
        self.vision = Path(vision) if vision else None
        self.card, self.context, self.name = card, int(context), name
        self.log_path = Path(log) if log else None
        self.extra = list(extra)
        self.port = None
        self.key = secrets.token_hex(16)
        self.process = None
        self._popen = popen
        self._tail = []
        self._reader = None
        self.lock = threading.Lock()

    def command(self, picture_tokens=True):
        cmd = [str(self.exe), "-m", str(self.model), "--alias", self.name, "--host", "127.0.0.1", "--port",
               str(self.port), "-c", str(self.context), "--jinja", "--api-key", self.key]
        if self.vision:
            cmd += ["--mmproj", str(self.vision)]
            if picture_tokens:                              # pointing at things in a picture needs it read finely
                cmd += ["--image-min-tokens", "1024"]
        if self.card is not None:
            cmd += ["-ngl", "99"]
        return cmd + self.extra

    def start(self, wait=READY_WAIT, clock=time.monotonic, sleep=time.sleep):
        """Start it and wait until it is ready. ForgeError, in plain words, if it does not get ready."""
        for path, what in ((self.exe, "llama-server's program"), (self.model, "The secretary's model file"),
                           (self.vision, "The secretary's vision file")):
            if path is not None and not Path(path).is_file():
                raise ForgeError(f"{what} is not where the settings say it is ({path}).")
        last = None
        for picture_tokens in (True, False):                # an older llama-server does not know the finer option
            self.port = free_port()
            self._launch(self.command(picture_tokens))
            last = self._until_ready(wait, clock, sleep)
            if last is None:
                return self
            self.stop()
            if "image-min-tokens" not in last and "invalid argument" not in last.lower():
                break
        raise ForgeError("The secretary's program (llama-server) did not get ready.", last)

    def _launch(self, cmd):
        env = dict(os.environ)
        env["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        if self.card is not None:
            env["CUDA_VISIBLE_DEVICES"] = str(self.card)
        self._tail = []
        try:
            self.process = self._popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                       env=env, cwd=str(self.exe.parent), text=True, encoding="utf-8",
                                       errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            raise ForgeError(f"llama-server could not be started ({e}).") from None
        tie_to_this_program(self.process)
        self._reader = threading.Thread(target=self._read, args=(self.process,), daemon=True)
        self._reader.start()

    def _read(self, process):
        """Keep what it writes: the last lines for a reason if it stops, all of it in the log."""
        log = None
        try:
            if self.log_path:
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                log = open(self.log_path, "a", encoding="utf-8")
            for line in process.stdout:
                line = line.rstrip().replace(self.key, "****")
                self._tail = (self._tail + [line])[-25:]
                if log:
                    log.write(time.strftime("%H:%M:%S ") + line + "\n")
                    log.flush()
        except (OSError, ValueError):
            pass
        finally:
            if log:
                log.close()

    def _until_ready(self, wait, clock, sleep):
        """None once it is ready; otherwise its last words (it stopped, or the wait ran out)."""
        until = clock() + wait
        while clock() < until:
            if self.process.poll() is not None:
                sleep(0.2)
                return "\n".join(self._tail[-12:]) or f"It stopped at once (exit code {self.process.returncode})."
            try:
                with self._open("/health", timeout=3) as answer:
                    if answer.status == 200:
                        return None
            except (urllib.error.URLError, OSError, ValueError):
                pass
            sleep(0.5)
        return f"It was still loading after {wait:.0f} seconds.\n" + "\n".join(self._tail[-6:])

    def _open(self, page, body=None, timeout=ANSWER_WAIT):
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{page}",
                                         data=None if body is None else json.dumps(body).encode("utf-8"),
                                         headers={"Authorization": f"Bearer {self.key}",
                                                  "Content-Type": "application/json"})
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))     # this computer only: no proxy
        return opener.open(request, timeout=timeout)

    @property
    def running(self):
        return self.process is not None and self.process.poll() is None

    def ask(self, words, pictures=(), system=None, shape=None, longest=1200, warmth=0.2, timeout=ANSWER_WAIT):
        """Its answer (text) to `words`, with `pictures` (paths) shown to it. shape: a JSON schema the answer must
        fit. ForgeError in plain words when it cannot answer."""
        if not self.running:
            raise ForgeError("The secretary's program is not running.")
        content = [picture_part(p) for p in pictures] + [{"type": "text", "text": words}]
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": content}]
        body = {"model": self.name, "messages": messages, "max_tokens": int(longest), "temperature": float(warmth)}
        if shape is not None:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "schema": shape}}
        with self.lock:
            try:
                with self._open("/v1/chat/completions", body, timeout) as answer:
                    data = json.loads(answer.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                said = e.read().decode("utf-8", "replace")[:500]
                raise ForgeError(f"The secretary could not answer (llama-server said {e.code}).", said) from None
            except (urllib.error.URLError, OSError, ValueError) as e:
                raise ForgeError(f"The secretary did not answer ({e}).") from None
        try:
            return data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            raise ForgeError("The secretary's answer could not be read.", json.dumps(data)[:500]) from None

    def stop(self):
        process, self.process = self.process, None
        if process is None:
            return
        try:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            pass
        let_go_of_pipes(process, self._reader)
