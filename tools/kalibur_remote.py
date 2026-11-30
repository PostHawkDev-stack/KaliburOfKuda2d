# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Drive KaliburOfKuda from a Command Prompt or another program. Needs nothing but Python.

KaliburOfKuda must be running with "Other programs" switched on (control window, HOTKEYS AND OTHER PROGRAMS).

    python tools/kalibur_remote.py status
    python tools/kalibur_remote.py react happy
    python tools/kalibur_remote.py mood shy            (mood none: no mood)
    python tools/kalibur_remote.py talk 3              (pretend to talk for 3 seconds)
    python tools/kalibur_remote.py voice 0.8           (open the mouth for a moment, as a voice would)
    python tools/kalibur_remote.py voice 0.8 o         (the same, saying "o")
    python tools/kalibur_remote.py dial look_x -0.6 2  (look left for 2 seconds)
    python tools/kalibur_remote.py thinking on
    python tools/kalibur_remote.py '{"do": "react", "name": "wink"}'
    add --port 47821 to use another port

From another Python program, copy send() (it is all there is to it):

    from kalibur_remote import send
    send({"do": "mood", "name": "cheerful"})
The protocol: docs/REMOTE_CONTROL.md.
"""
import json
import socket
import sys

PORT = 47821


class Remote:
    """One connection, kept open for many commands (a program sending the voice level 30 times a second should
    keep one of these instead of connecting each time)."""

    def __init__(self, port=PORT, timeout=3.0):
        self.sock = socket.create_connection(("127.0.0.1", int(port)), timeout=timeout)
        self.pending = b""

    def send(self, command):
        self.sock.sendall((json.dumps(command) + "\n").encode("utf-8"))
        while b"\n" not in self.pending:
            data = self.sock.recv(4096)
            if not data:
                raise ConnectionError("KaliburOfKuda closed the connection.")
            self.pending += data
        line, self.pending = self.pending.split(b"\n", 1)
        return json.loads(line.decode("utf-8"))

    def close(self):
        self.sock.close()


def send(command, port=PORT):
    """Send one command and give back KaliburOfKuda's answer (a dict with "ok")."""
    remote = Remote(port)
    try:
        return remote.send(command)
    finally:
        remote.close()


def command_from(words):
    """Command-line words -> a command."""
    if not words:
        raise ValueError("Say what to do: status, react NAME, mood NAME, talk SECONDS, voice LEVEL [VOWEL], "
                         "dial NAME VALUE [SECONDS], thinking on/off, or a JSON command.")
    first = words[0]
    if first.startswith("{"):
        return json.loads(" ".join(words))
    rest = words[1:]
    if first in ("status", "hello"):
        return {"do": first}
    if first in ("react", "mood") and len(rest) == 1:
        return {"do": first, "name": rest[0]}
    if first == "talk":
        return {"do": "talk", "seconds": float(rest[0]) if rest else 3.0}
    if first == "voice" and len(rest) in (1, 2):
        command = {"do": "voice", "level": float(rest[0])}
        if len(rest) == 2:
            command["vowel"] = rest[1]
        return command
    if first == "dial" and len(rest) in (2, 3):
        command = {"do": "dial", "name": rest[0], "value": float(rest[1])}
        if len(rest) == 3:
            command["hold"] = float(rest[2])
        return command
    if first == "thinking" and len(rest) == 1:
        return {"do": "thinking", "on": rest[0].lower() in ("on", "1", "yes", "true")}
    raise ValueError(f'"{" ".join(words)}" is not a command this tool knows (see the top of the file).')


def main(argv=None):
    words = list(sys.argv[1:] if argv is None else argv)
    port = PORT
    if "--port" in words:
        at = words.index("--port")
        port = int(words[at + 1])
        del words[at:at + 2]
    try:
        command = command_from(words)
    except ValueError as e:
        print(e)
        return 2
    try:
        answer = send(command, port)
    except OSError as e:
        print(f"KaliburOfKuda is not listening on port {port} ({e}). In its control window, switch "
              "\"Other programs\" on.")
        return 1
    print(json.dumps(answer, indent=2))
    return 0 if answer.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
