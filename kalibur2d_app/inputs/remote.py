# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Other programs drive the avatar: PostHawk, a chat bot, a game, a script. Needs nothing but
Python. The protocol is our own and is written down in docs/REMOTE_CONTROL.md.

- A listening socket on this computer only (127.0.0.1, port 47821 unless changed). Nothing outside this
  computer can connect, and nothing goes to the internet.
- One command per line, as a JSON object with "do": {"do": "react", "name": "happy"}. One answer per command,
  also one JSON line: {"ok": true, ...} or {"ok": false, "error": "plain words"}.
- A line that is not such a command ends the connection at once. So a web page that tries to talk to it the
  way browsers talk (its first line is "POST / HTTP/1.1") is cut off before anything it sends is read.
- Each connection has a thread of its own that only reads and writes lines. The commands themselves are done
  on the window thread (poll, once a picture), so they never race with drawing.
- Its dial writes count with the REMOTE priority (kalibur2d/dials.py) and always run out (a hold), so a program
  that stops talking cannot leave the avatar stuck.
- Off until you switch it on.
"""
import json
import queue
import socket
import threading

from . import Input

HOST = "127.0.0.1"
DEFAULT_PORT = 47821
LONGEST_LINE = 64 * 1024
ANSWER_WITHIN = 2.0          # seconds a connection waits for the window thread to do its command
PER_PICTURE = 50             # commands done in one picture at most (the rest wait for the next)


class RemoteControl(Input):
    name = "remote"
    label = "Control from other programs"

    def __init__(self, handle=None, port=DEFAULT_PORT, host=HOST):
        """handle(command, now) -> answer (a dict): the program does a command; called on the window thread."""
        self.handle = handle
        self.port, self.host = int(port), host
        self.enabled = False
        self.server = None
        self.trouble = ""
        self.connections = 0            # open now
        self.done = 0                   # commands done since switched on
        self._waiting = queue.Queue()   # (command, answer box, done event)
        self._threads = []
        self._lock = threading.Lock()
        self._stop = threading.Event()

    ready = True
    problem = ""

    # ---- on and off
    def turn_on(self, port=None):
        """Start listening. False (and `trouble` says why) if the port cannot be had."""
        if port is not None:
            self.port = int(port)
        if self.server is not None:
            return True
        self._stop.clear()
        server = None
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):            # Windows: no other program may share it
                server.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            server.bind((self.host, self.port))
            server.listen(8)
            server.settimeout(0.25)
        except OSError as e:
            if server is not None:
                server.close()
            self.trouble = (f"Port {self.port} cannot be used ({e.strerror or e}). Another program may have it: "
                            "choose another port.")
            self.enabled = False
            return False
        self.server, self.trouble, self.done = server, "", 0
        self.enabled = True
        thread = threading.Thread(target=self._accept, name="KaliburOfKuda remote control", daemon=True)
        self._threads = [thread]
        thread.start()
        return True

    def turn_off(self, dials=None, wait=2.0):
        self.enabled = False
        self._stop.set()
        server, self.server = self.server, None
        if server is not None:
            try:
                server.close()
            except OSError:
                pass
        for thread in list(self._threads):
            if thread is not threading.current_thread():
                thread.join(wait)
        self._threads = []
        self._answer_all({"ok": False, "error": "KaliburOfKuda stopped listening."})
        if dials is not None:
            self.stop(dials)

    def close(self):
        self.turn_off()

    # ---- the listening threads
    def _accept(self):
        server = self.server
        while not self._stop.is_set():
            try:
                conn, _ = server.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            thread = threading.Thread(target=self._serve, args=(conn,), name="KaliburOfKuda remote connection",
                                      daemon=True)
            with self._lock:
                self._threads = [t for t in self._threads if t.is_alive()] + [thread]
            thread.start()

    def _serve(self, conn):
        with self._lock:
            self.connections += 1
        try:
            conn.settimeout(0.5)
            pending = b""
            while not self._stop.is_set():
                try:
                    data = conn.recv(4096)
                except socket.timeout:
                    continue
                if not data:
                    break
                pending += data
                while b"\n" in pending:
                    line, pending = pending.split(b"\n", 1)
                    if not line.strip():
                        continue
                    command = _read(line)
                    if command is None:
                        _send(conn, {"ok": False, "error": "Each line must be one JSON object with \"do\" "
                                                           "(docs/REMOTE_CONTROL.md). Closing."})
                        return
                    _send(conn, self._ask(command))
                if len(pending) > LONGEST_LINE:
                    _send(conn, {"ok": False, "error": "That line is too long. Closing."})
                    return
        except OSError:
            pass
        finally:
            with self._lock:
                self.connections -= 1
            try:
                conn.close()
            except OSError:
                pass

    def _ask(self, command):
        box, done = {}, threading.Event()
        self._waiting.put((command, box, done))
        if not done.wait(ANSWER_WITHIN):
            return {"ok": False, "error": "KaliburOfKuda did not answer in time (it may be busy opening a rig)."}
        return box.get("answer", {"ok": False, "error": "No answer."})

    def _answer_all(self, answer):
        while True:
            try:
                _, box, done = self._waiting.get_nowait()
            except queue.Empty:
                return
            box["answer"] = answer
            done.set()

    # ---- each picture (window thread)
    def poll(self, now, dials=None):
        for _ in range(PER_PICTURE):
            try:
                command, box, done = self._waiting.get_nowait()
            except queue.Empty:
                return
            try:
                answer = self.handle(command, now) if self.handle is not None else {"ok": False}
            except ValueError as e:
                answer = {"ok": False, "error": str(e)}
            except Exception as e:
                answer = {"ok": False, "error": f"Something went wrong ({type(e).__name__}: {e})."}
            if not isinstance(answer, dict):
                answer = {"ok": True}
            answer.setdefault("ok", True)
            self.done += 1
            box["answer"] = answer
            done.set()

    # ---- words for the control window: (text, colour)
    def words(self):
        if self.trouble:
            return self.trouble, "bad"
        if not self.enabled:
            return f"Off. Switch it on and programs on this computer can drive her (port {self.port}).", "soft"
        return (f"Listening on {self.host}:{self.port} (this computer only). {self.connections} connected, "
                f"{self.done} commands so far."), "good"


def _read(line):
    """One line -> a command (a dict with a "do" text), or None if it is not one."""
    try:
        command = json.loads(line.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(command, dict) or not isinstance(command.get("do"), str):
        return None
    return command


def _send(conn, answer):
    conn.sendall((json.dumps(answer, separators=(",", ":")) + "\n").encode("utf-8"))
