# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Control from other programs (kalibur2d_app/inputs/remote.py, tools/kalibur_remote.py) over a real socket on
this computer: one JSON command per line, answers only once the window thread has done it, anything else cut
off at once, and plain words for every problem. Needs nothing but Python."""
import socket
import sys
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools"))
import support  # noqa: E402,F401
import kalibur_remote  # noqa: E402
from kalibur2d_app.inputs import remote as R  # noqa: E402


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Remote(unittest.TestCase):
    def setUp(self):
        self.done = []

        def handle(command, now):
            self.done.append(command)
            if command["do"] == "fail":
                raise ValueError("That cannot be done.")
            if command["do"] == "crash":
                raise RuntimeError("oops")
            return {"echo": command.get("name")}

        self.remote = R.RemoteControl(handle=handle, port=free_port())
        self.addCleanup(self.remote.close)
        self.pumping = True

        def pump():                                 # the window thread, once a picture
            while self.pumping:
                self.remote.poll(time.monotonic())
                time.sleep(0.01)
        self.pump = threading.Thread(target=pump, daemon=True)

    def tearDown(self):
        self.pumping = False

    def test_commands_are_done_on_the_window_thread_and_answered(self):
        self.assertTrue(self.remote.turn_on())
        self.pump.start()
        client = kalibur_remote.Remote(self.remote.port)
        self.addCleanup(client.close)
        self.assertEqual(client.send({"do": "react", "name": "happy"}), {"echo": "happy", "ok": True})
        self.assertEqual(client.send({"do": "fail"}), {"ok": False, "error": "That cannot be done."})
        self.assertIn("RuntimeError: oops", client.send({"do": "crash"})["error"])
        self.assertEqual(client.send({"do": "mood", "name": "shy"})["echo"], "shy", "the line stays open")
        self.assertEqual([c["do"] for c in self.done], ["react", "fail", "crash", "mood"])
        self.assertIn("1 connected", self.remote.words()[0])

    def test_one_shot_from_the_tool(self):
        self.remote.turn_on()
        self.pump.start()
        self.assertEqual(kalibur_remote.send({"do": "react", "name": "wink"}, self.remote.port)["echo"], "wink")
        self.assertEqual(kalibur_remote.main(["react", "blink", "--port", str(self.remote.port)]), 0)
        self.assertEqual(kalibur_remote.command_from(["dial", "look_x", "-0.5", "2"]),
                         {"do": "dial", "name": "look_x", "value": -0.5, "hold": 2.0})
        self.assertEqual(kalibur_remote.command_from(["thinking", "on"]), {"do": "thinking", "on": True})

    def test_anything_that_is_not_a_command_is_cut_off_at_once(self):
        self.remote.turn_on()
        self.pump.start()
        for first in (b"POST / HTTP/1.1\r\n", b"[1, 2]\n", b'{"name": "happy"}\n'):
            with socket.create_connection(("127.0.0.1", self.remote.port), timeout=3) as s:
                s.sendall(first + b'Content-Type: text/plain\r\n\r\n{"do": "react", "name": "happy"}\n')
                answer = s.makefile("rb").read()               # until it closes
            self.assertIn(b"Closing", answer)
            self.assertEqual(answer.count(b"\n"), 1, "one answer, then closed")
        self.assertEqual(self.done, [], "nothing after the bad line was done")

    def test_nothing_is_done_while_the_window_thread_is_busy(self):
        self.remote.turn_on()
        old = R.ANSWER_WITHIN
        R.ANSWER_WITHIN = 0.3
        self.addCleanup(setattr, R, "ANSWER_WITHIN", old)
        answer = kalibur_remote.send({"do": "react", "name": "happy"}, self.remote.port)
        self.assertFalse(answer["ok"])
        self.assertIn("did not answer in time", answer["error"])

    def test_only_this_computer_and_a_port_in_use_is_said_plainly(self):
        self.assertTrue(self.remote.turn_on())
        self.assertEqual(self.remote.server.getsockname()[0], "127.0.0.1")
        other = R.RemoteControl(port=self.remote.port)
        self.assertFalse(other.turn_on())
        self.assertIn(f"Port {self.remote.port} cannot be used", other.words()[0])

    def test_switching_off_answers_what_waits_and_closes_the_port(self):
        self.remote.turn_on()
        port = self.remote.port
        answers = []
        t = threading.Thread(target=lambda: answers.append(kalibur_remote.send({"do": "react"}, port)))
        t.start()
        time.sleep(0.3)
        self.remote.turn_off()
        t.join(3)
        self.assertEqual(answers[0]["ok"], False)
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
        self.assertIn("Off", self.remote.words()[0])


if __name__ == "__main__":
    unittest.main()
