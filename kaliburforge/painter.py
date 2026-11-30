# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The painting helper: the program that runs the drawing model and the cut-out model, started, asked and
stopped. Needs numpy and OpenCV here; the helper itself needs the maker's Python (docs/FORGE.md).

The models need big libraries (PyTorch and others) that KaliburOfKuda itself never loads. So they run in a
helper of their own, workers/paint_worker.py, started with the maker's Python. This file is the Forge's side of
the talk between them:

- one request at a time goes to the helper as one line of JSON; its answer comes back as one line that begins
  with a mark of our own (whatever else the libraries print goes to the helper's log);
- pictures travel as files in the job's folder, never through the pipe;
- which card: the card's number is handed over as CUDA_VISIBLE_DEVICES, cards counted in PCI bus order, so
  inside the helper the chosen card is always "the first one";
- the helper stops by itself when the Forge closes (its pipe closes), and is tied to the Forge on Windows.

    painter = Painter(python, card=0, log=..., work=folder)
    painter.hello()                                   what it runs on, in words
    painter.draw(model=..., prompt=..., sketch=...)   -> [paths of pictures]
    painter.cut(model, picture, boxes)                -> {name: mask}
    painter.repaint(colour, hidden, words)            -> the picture with the hidden place painted
    painter.close()
"""
import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

from .errors import ForgeError
from .llama import let_go_of_pipes, tie_to_this_program

MARK = "@@kalibur@@ "
WORKER = Path(__file__).resolve().parent.parent / "workers" / "paint_worker.py"
START_WAIT = 180.0
LONG_WAIT = 3600.0


class Painter:
    def __init__(self, python, card=None, log=None, work=None, worker=WORKER, popen=subprocess.Popen):
        self.python, self.card = str(python), card
        self.log_path = Path(log) if log else None
        self.work = Path(work) if work else None
        self.worker = Path(worker)
        self._popen = popen
        self.process = None
        self._reader = None
        self._answers = queue.Queue()
        self.progress = None                    # called with (share done 0 to 1, words) while a request runs
        self.lock = threading.Lock()
        self.brain = None                       # {"model", "config", "sketch"}: set by whoever uses repaint
        self.words = ""                         # what she wears, for repaint (from the job sheet)

    # ---- the helper itself
    def start(self):
        if self.process is not None and self.process.poll() is None:
            return self
        if not Path(self.python).is_file():
            raise ForgeError(f"The maker's Python is not where the settings say it is ({self.python}). "
                             "\"Set up the maker.bat\" makes it.")
        env = dict(os.environ)
        env["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        env["PYTHONIOENCODING"] = "utf-8"
        env["HF_HUB_OFFLINE"] = "1"             # the models are files on this computer: nothing is fetched
        env["TRANSFORMERS_OFFLINE"] = "1"
        if self.card is not None:
            env["CUDA_VISIBLE_DEVICES"] = str(self.card)
        try:
            self.process = self._popen([self.python, "-u", str(self.worker)], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True,
                                       encoding="utf-8", errors="replace", bufsize=1,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            raise ForgeError(f"The painting helper could not be started ({e}).") from None
        tie_to_this_program(self.process)
        self._answers = queue.Queue()
        self._reader = threading.Thread(target=self._read, args=(self.process, self._answers), daemon=True)
        self._reader.start()
        return self

    def _read(self, process, answers):
        log = None
        try:
            if self.log_path:
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                log = open(self.log_path, "a", encoding="utf-8")
            for line in process.stdout:
                line = line.rstrip("\r\n")
                if line.startswith(MARK):
                    try:
                        answers.put(json.loads(line[len(MARK):]))
                        continue
                    except json.JSONDecodeError:
                        pass
                if log and line.strip():
                    log.write(time.strftime("%H:%M:%S ") + line + "\n")
                    log.flush()
        except (OSError, ValueError):
            pass
        finally:
            answers.put(None)                   # it has ended
            if log:
                log.close()

    def ask(self, do, wait=LONG_WAIT, **details):
        """One request; its answer (a dict). ForgeError in plain words when it fails or the helper ends."""
        with self.lock:
            self.start()
            try:
                self.process.stdin.write(json.dumps(dict(details, do=do)) + "\n")
                self.process.stdin.flush()
            except (OSError, ValueError):
                raise ForgeError("The painting helper has stopped. Its log says why.") from None
            until = time.monotonic() + wait
            while True:
                try:
                    answer = self._answers.get(timeout=max(min(until - time.monotonic(), 1.0), 0.05))
                except queue.Empty:
                    if time.monotonic() >= until:
                        self.close()
                        raise ForgeError(f"The painting helper did not answer in {wait:.0f} seconds; it was "
                                         "stopped.") from None
                    continue
                if answer is None:
                    ended, self.process = self.process, None
                    try:
                        ended.wait(timeout=5)
                    except (OSError, subprocess.TimeoutExpired):
                        pass
                    let_go_of_pipes(ended, self._reader)
                    raise ForgeError("The painting helper stopped before it answered. Its log says why "
                                     f"({self.log_path.name if self.log_path else 'no log was kept'}).")
                if "progress" in answer:
                    if self.progress:
                        self.progress(float(answer["progress"]), str(answer.get("words", "")))
                    continue
                if not answer.get("ok"):
                    raise ForgeError(str(answer.get("error") or "The painting helper could not do that."),
                                     answer.get("said", ""))
                return answer

    def close(self):
        process, self.process = self.process, None
        if process is None:
            return
        try:
            process.stdin.write(json.dumps({"do": "bye"}) + "\n")
            process.stdin.flush()
            process.stdin.close()
            process.wait(timeout=8)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            try:
                process.kill()
                process.wait(timeout=8)
            except (OSError, subprocess.TimeoutExpired):
                pass
        let_go_of_pipes(process, self._reader)

    # ---- what it is asked
    def hello(self):
        """What the helper runs on, in words (and whether it is quick at half precision)."""
        return self.ask("hello", wait=START_WAIT)

    def draw(self, model, prompt, negative, out, config=None, sketch=None, sketch_model=None, size=(832, 1216),
             steps=28, guide=5.0, seed=1, hold=0.6, count=1, redraw=None, change=0.55, until=0.6):
        """Pictures drawn by the drawing model: [paths]. sketch: a line sketch's path, held to with strength
        `hold` for the first `until` share of the steps (needs sketch_model). redraw: a picture's path to draw again, changed by `change` (0 to 1)."""
        answer = self.ask("draw", model=str(model), config=str(config) if config else None, prompt=prompt,
                          negative=negative, out=str(out), sketch=str(sketch) if sketch else None,
                          sketch_model=str(sketch_model) if sketch_model else None, width=int(size[0]),
                          height=int(size[1]), steps=int(steps), guide=float(guide), seed=int(seed),
                          hold=float(hold), until=float(until), count=int(count), redraw=str(redraw) if redraw else None,
                          change=float(change))
        return [Path(p) for p in answer.get("pictures", [])]

    def cut(self, model, picture, boxes):
        """{name: mask (bool array)} from the cut-out model for boxes {name: (x0, y0, x1, y1)} on a picture."""
        import cv2
        if not boxes:
            return {}
        folder = self._work() / "cut"
        folder.mkdir(parents=True, exist_ok=True)
        answer = self.ask("cut", model=str(model), picture=str(picture), out=str(folder),
                          boxes={k: [int(v) for v in b] for k, b in boxes.items()})
        masks = {}
        for name, path in answer.get("masks", {}).items():
            mask = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_GRAYSCALE)
            if mask is not None:
                masks[name] = mask > 127
        return masks

    def repaint(self, colour, hidden, words=""):
        """`colour` (BGR picture) with the place `hidden` (a mask) painted by the drawing model, to carry on what
        is round it. Only the hidden place changes. Needs self.brain to say which model."""
        import cv2
        if not self.brain:
            raise ForgeError("No drawing model was named for repainting.")
        ys, xs = np.nonzero(hidden)
        if not len(ys):
            return colour
        h, w = hidden.shape
        pad = 96
        x0, y0 = max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0)
        x1, y1 = min(int(xs.max()) + pad, w), min(int(ys.max()) + pad, h)
        # the drawing model only draws well near the size it was taught at, so a small place is made bigger for it
        scale = min(1024.0 / max(x1 - x0, y1 - y0), 4.0)
        tw, th = max(int((x1 - x0) * scale) // 8 * 8, 64), max(int((y1 - y0) * scale) // 8 * 8, 64)
        folder = self._work() / "repaint"
        folder.mkdir(parents=True, exist_ok=True)
        small = cv2.resize(colour[y0:y1, x0:x1], (tw, th), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
        mask = cv2.resize(hidden[y0:y1, x0:x1].astype(np.uint8) * 255, (tw, th), interpolation=cv2.INTER_LINEAR)
        mask = cv2.dilate(mask, np.ones((9, 9), np.uint8))
        cv2.imencode(".png", small)[1].tofile(str(folder / "in.png"))
        cv2.imencode(".png", mask)[1].tofile(str(folder / "mask.png"))
        prompt = ", ".join(t for t in (self.words, words, "simple background, white background") if t)
        self.ask("repaint", model=str(self.brain["model"]), config=self.brain.get("config"),
                 picture=str(folder / "in.png"), mask=str(folder / "mask.png"), out=str(folder / "out.png"),
                 prompt=prompt, negative=self.brain.get("negative", ""), steps=24, guide=5.0, seed=1, change=0.9)
        back = cv2.imdecode(np.fromfile(str(folder / "out.png"), np.uint8), cv2.IMREAD_COLOR)
        if back is None:
            raise ForgeError("The painting helper's picture could not be read back.")
        back = cv2.resize(back, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if scale > 1 else cv2.INTER_CUBIC)
        out = colour.copy()
        place = hidden[y0:y1, x0:x1]
        out[y0:y1, x0:x1][place] = back[place]
        return out

    def _work(self):
        if self.work is None:
            raise ForgeError("The painting helper was given no folder to work in.")
        return self.work
