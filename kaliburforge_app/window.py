# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""KaliburForge's window: a character taken from a sketch to a rig, with the two gates where you decide.

Down the left, in the order things happen:
    THE CHARACTER   her name, your description, your sketch or drawing, and who her art is by
    1 JOB SHEET     what the drawing model will be told: written by the secretary, yours to change
    2 GATE 1        her drawing: draw, look, approve it or send it back with a note
    3 GATE 2        her rig: make it, try her out in KaliburOfKuda, approve it, or send it back with a change
                    (her eyes and mouth pointed out by hand, boxes drawn round her eyes, mouth and ears in the
                    marking window, which zooms, or how far her hair swings) and have it made again
On the right: the picture the step in hand is about (it can be opened full size), what has happened, in plain
words, and SET UP: what the maker has on this computer, and where llama-server is.

Anything that takes time (a model loading, a drawing, a rig) runs on a thread of its own; the window only shows
what it says and gives the buttons back when it is done. One thing runs at a time.
"""
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

import cv2
import numpy as np

from kalibur2d import __version__
from kalibur2d.errors import RigError
from kalibur2d.imaging import imread, imwrite
from kalibur2d_app.display import PictureMaker
from kalibur2d_app.logbook import Logbook
from kalibur2d_app.paths import ROOT
from kalibur2d_app.theme import (BAD, BG, FG, FIELD, GOOD, SOFT, WARN, Choice, FlatButton, Switch, Theme, row,
                                 section, words)
from kaliburforge.errors import ForgeError
from kaliburforge.forge import Forge
from kaliburforge.setup import ready_words

from .marker import Marker

SHOW = (420, 480)               # the biggest a picture is shown in the window, in pixels
STAGE_WORDS = {"new": "Nothing made yet.", "sheet": "The job sheet is written. Next: draw her.",
               "drawn": "A drawing is waiting at gate 1: approve it, or send it back with a note.",
               "approved": "Gate 1 is passed. Next: make her rig.",
               "rigged": "Her rig is waiting at gate 2: try her out, then approve it or send it back with a change.",
               "packed": "Gate 2 is passed: she is in the rigs folder, ready to open in KaliburOfKuda."}
WIDE = 460                      # how wide the words beside a picture run before they wrap, in pixels
POINT_AT = ("the eye on the LEFT of the picture", "the eye on the RIGHT of the picture", "the middle of her mouth")
SWAYS = (("Still", 0.0), ("Less", 0.5), ("As made", 1.0), ("More", 1.5))


def open_with_its_program(path):
    """Open a file with whatever program this computer uses for its kind."""
    import os
    if hasattr(os, "startfile"):
        os.startfile(str(path))                             # Windows
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])


class ForgeWindow:
    def __init__(self, places, hidden=False):
        self.places = places
        self.log = Logbook(places.forge_log)
        self.forge = Forge(places, log=self.log.write)
        self.job = None
        self.busy = None                    # what is being done now, in words
        self.closed = False
        self._said = queue.Queue()          # words and results from the working thread, for the window thread
        self._shown = None                  # the picture on show (kept, or Tk lets go of it)
        self._scale = 1.0                   # how much smaller than itself the picture on show is drawn
        self._points = None                 # gate 2, pointing: the places pressed so far (None: not pointing)
        self.marker = None                  # gate 2: the marking window, while it is open
        self.launch = subprocess.Popen      # how another program is started (the checks put a stand-in here)
        self.open_file = open_with_its_program      # how a picture is opened full size (likewise)
        self._shown_path = None             # the file of the picture on show
        self.root = tk.Tk()
        self.root.title(f"KaliburForge {__version__}")
        self.root.configure(bg=BG)
        if hidden:
            self.root.withdraw()
        self.theme = Theme(self.root)
        self.pictures = PictureMaker(tk, self.root)
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._timer = self.root.after(100, self._listen)
        self.forge.progress = lambda share, said: self._said.put(("words", said))
        self.refresh()

    # ---- the window's parts
    def _build(self):
        t = self.theme
        outer = tk.Frame(self.root, bg=BG, padx=16, pady=12)
        outer.pack(fill="both", expand=True)
        left = tk.Frame(outer, bg=BG)
        left.pack(side="left", fill="y", anchor="n")
        right = tk.Frame(outer, bg=BG)
        right.pack(side="left", fill="both", expand=True, padx=(20, 0), anchor="n")

        tk.Label(left, text="KaliburForge", font=t.bold, bg=BG, fg=FG, anchor="w").pack(fill="x")
        words(left, t, "From one drawing to a character KaliburOfKuda can run. docs/FORGE.md walks through it.")

        section(left, t, "THE CHARACTER")
        r = row(left)
        tk.Label(r, text="Her name", font=t.small, bg=BG, fg=FG, width=14, anchor="w").pack(side="left")
        self.name = self._entry(r, 26)
        self.name.bind("<Return>", lambda e: self.open_job())
        FlatButton(r, t, "Open", self.open_job, small=True).pack(side="left", padx=(8, 0))
        words(left, t, "Describe her (hair, eyes, what she wears): short phrases with commas work best.", pady=(6, 0))
        self.description = tk.Text(left, height=4, width=58, bg=FIELD, fg=FG, insertbackground=FG, relief="flat",
                                   font=t.small, wrap="word")
        self.description.pack(fill="x", pady=2)
        r = row(left)
        self.pick_button = FlatButton(r, t, "Choose a sketch or drawing...", self.choose_picture)
        self.pick_button.pack(side="left")
        self.picture_words = words(left, t, "")
        r = row(left)
        self.finished = Switch(r, t, False, self._set_finished)
        self.finished.pack(side="left")
        tk.Label(r, text="  This picture is already finished: make her rig from it as it is", font=t.small, bg=BG,
                 fg=FG).pack(side="left")
        r = row(left)
        self.ai = Switch(r, t, True, lambda on: self._keep_credit())
        self.ai.pack(side="left")
        tk.Label(r, text="  Her art is AI-generated", font=t.small, bg=BG, fg=FG).pack(side="left")
        r = row(left)
        tk.Label(r, text="Concept art by", font=t.small, bg=BG, fg=FG, width=14, anchor="w").pack(side="left")
        self.made_with = self._entry(r, 14)
        tk.Label(r, text="  brought in by", font=t.small, bg=BG, fg=FG).pack(side="left")
        self.made_by = self._entry(r, 14)
        words(left, t, "Who or what made her sketch or concept art (an artist, or an AI tool such as Grok by xAI), and "
                       "you. The models KaliburForge itself uses on her are added to her CREDITS.txt by themselves.")

        section(left, t, "1  JOB SHEET")
        r = row(left)
        self.sheet_button = FlatButton(r, t, "Write the job sheet", self.write_sheet)
        self.sheet_button.pack(side="left")
        self.keep_button = FlatButton(r, t, "Keep my changes", self.keep_prompt, small=True)
        self.keep_button.pack(side="left", padx=(8, 0))
        self.prompt = tk.Text(left, height=5, width=58, bg=FIELD, fg=FG, insertbackground=FG, relief="flat",
                              font=t.small, wrap="word")
        self.prompt.pack(fill="x", pady=2)

        section(left, t, "2  GATE 1: HER DRAWING")
        r = row(left)
        self.draw_button = FlatButton(r, t, "Draw her", self.draw)
        self.draw_button.pack(side="left")
        self.again_button = FlatButton(r, t, "Draw another", lambda: self.draw(another=True), small=True)
        self.again_button.pack(side="left", padx=(8, 0))
        self.approve_button = FlatButton(r, t, "Approve this drawing", self.approve)
        self.approve_button.pack(side="left", padx=(8, 0))
        r = row(left)
        self.note = self._entry(r, 40)
        self.back_button = FlatButton(r, t, "Send back with this note", self.send_back, small=True)
        self.back_button.pack(side="left", padx=(8, 0))

        section(left, t, "3  GATE 2: HER RIG")
        r = row(left)
        self.rig_button = FlatButton(r, t, "Make her rig", self.make_rig)
        self.rig_button.pack(side="left")
        self.try_button = FlatButton(r, t, "Try her out", self.try_out)
        self.try_button.pack(side="left", padx=(8, 0))
        self.pack_button = FlatButton(r, t, "Approve: put her in rigs", self.pack)
        self.pack_button.pack(side="left", padx=(8, 0))
        words(left, t, "Something not right? Send it back with a change:", pady=(6, 0))
        r = row(left)
        self.point_button = FlatButton(r, t, "Point out her eyes and mouth...", self.start_pointing, small=True)
        self.point_button.pack(side="left")
        self.forget_button = FlatButton(r, t, "Forget my marks", self.forget_marks, small=True)
        self.forget_button.pack(side="left", padx=(8, 0))
        r = row(left)
        self.mark_button = FlatButton(r, t, "Draw boxes round her parts (zooms in)...", self.open_marker, small=True)
        self.mark_button.pack(side="left")
        r = row(left)
        tk.Label(r, text="Her hair and ears swing", font=t.small, bg=BG, fg=FG).pack(side="left", padx=(0, 8))
        self.sway = Choice(r, t, SWAYS, 1.0, self.set_sway)
        self.sway.pack(side="left")

        self.stage = words(right, t, "", FG, small=False, wrap=WIDE)
        self.status = words(right, t, "", SOFT, wrap=WIDE, pady=(2, 6))
        self.view = tk.Label(right, bg=BG, anchor="nw", bd=0, padx=0, pady=0, highlightthickness=0)
        self.view.pack(anchor="nw")
        self.view.bind("<Button-1>", self._pressed_picture)
        self.caption = words(right, t, "", SOFT, wrap=WIDE)
        r = row(right)
        self.full_button = FlatButton(r, t, "Open this picture full size", self.open_shown, small=True)
        self.full_button.pack(side="left")
        self.said = tk.Text(right, height=9, width=64, bg=FIELD, fg=FG, relief="flat", font=t.small, wrap="word")
        self.said.pack(fill="both", expand=True, pady=(8, 0))
        self.said.tag_configure("bad", foreground=BAD)
        self.said.tag_configure("good", foreground=GOOD)
        self.said.tag_configure("warn", foreground=WARN)

        section(right, t, "SET UP")
        r = row(right)
        FlatButton(r, t, "Check what is here", self.check, small=True).pack(side="left")
        FlatButton(r, t, "Choose llama-server...", self.choose_llama, small=True).pack(side="left", padx=(8, 0))
        r = row(right)
        tk.Label(r, text="Use", font=t.small, bg=BG, fg=FG).pack(side="left")
        self.switches = {}
        for key, label in (("use_secretary", "the secretary"), ("use_brain", "the drawing model"),
                           ("use_finish", "the finishing models")):
            self.switches[key] = Switch(r, t, self.forge.settings.get(key), lambda on, k=key: self._use(k, on))
            self.switches[key].pack(side="left", padx=(10, 0))
            tk.Label(r, text=f" {label}", font=t.small, bg=BG, fg=FG).pack(side="left")

    def _entry(self, parent, width):
        entry = tk.Entry(parent, width=width, bg=FIELD, fg=FG, insertbackground=FG, relief="flat",
                         font=self.theme.small)
        entry.pack(side="left")
        return entry

    # ---- saying things
    def tell(self, text, kind=None):
        self.said.insert("end", str(text).rstrip() + "\n", *((kind,) if kind else ()))
        self.said.see("end")
        self.log.write(str(text))

    def show(self, path, caption=""):
        """Put a picture on show (scaled to fit), with words under it."""
        try:
            picture = imread(path)
        except RigError as e:
            self.caption.configure(text=str(e))
            return
        if picture.shape[2] == 4:                        # see-through parts shown on a checker of two greys
            h, w = picture.shape[:2]
            check = ((np.add.outer(np.arange(h) // 16, np.arange(w) // 16) % 2) * 40 + 60).astype(np.float32)[..., None]
            a = picture[..., 3:4].astype(np.float32) / 255.0
            picture = (picture[..., :3] * a + check * (1 - a)).astype(np.uint8)
        h, w = picture.shape[:2]
        scale = min(SHOW[0] / w, SHOW[1] / h, 1.0)
        self._scale = scale
        if scale < 1.0:
            picture = cv2.resize(picture, (max(int(w * scale), 1), max(int(h * scale), 1)), interpolation=cv2.INTER_AREA)
        self._shown = self.pictures.picture(np.ascontiguousarray(picture[..., ::-1]))
        self._shown_path = Path(path)
        self.view.configure(image=self._shown)
        self.caption.configure(text=caption)
        self.full_button.set_enabled(True)

    def open_shown(self):
        """Open the picture on show in the computer's own picture viewer, at its full size."""
        if self._shown_path is None or not self._shown_path.is_file():
            return
        try:
            self.open_file(self._shown_path)
        except OSError as e:
            self.tell(f"The picture could not be opened ({e}). It is here: {self._shown_path}", "warn")

    def refresh(self):
        job, free = self.job, self.busy is None
        stage = job.stage if job else "new"
        has_picture = bool(job and job.sketch)
        drawn = bool(job and job.data.get("drawing") and Path(job.data["drawing"]).is_file())
        finished = bool(job and job.data.get("finished"))
        self.stage.configure(text=(f"{job.name}: " if job else "Give her a name and press Open. ") +
                             (STAGE_WORDS[stage] if job else ""))
        self.status.configure(text=(self.busy + "...") if self.busy else "")
        self.pick_button.set_enabled(free and job is not None)
        self.sheet_button.set_enabled(free and job is not None and not finished)
        self.keep_button.set_enabled(free and job is not None and bool(job.data.get("prompt")))
        self.draw_button.set_enabled(free and has_picture or (free and job is not None and not finished))
        self.again_button.set_enabled(free and drawn and not finished)
        self.back_button.set_enabled(free and drawn and not finished)
        self.approve_button.set_enabled(free and drawn)
        self.rig_button.set_enabled(free and job is not None and job.approved.is_file())
        self.full_button.set_enabled(self._shown_path is not None)
        ready = bool(job and (job.rig / "rig.json").is_file())
        self.try_button.set_enabled(ready)
        self.pack_button.set_enabled(free and ready)
        can_change = free and job is not None and job.approved.is_file()
        self.point_button.set_enabled(can_change)
        self.point_button.set_chosen(self._points is not None)
        self.mark_button.set_enabled(can_change)
        self.forget_button.set_enabled(can_change and bool(job.tweaks.get("marks")))
        for button in self.sway.buttons.values():
            button.set_enabled(can_change)

    # ---- one thing at a time, on its own thread
    def work(self, doing, func, done=None):
        if self.busy is not None or self.closed:
            return
        self.busy = doing
        self.refresh()

        def run():
            try:
                self._said.put(("done", done, func()))
            except (ForgeError, RigError) as e:
                self._said.put(("problem", str(e), getattr(e, "said", "")))
            except Exception as e:                          # anything unforeseen: said, and written down in full
                import traceback
                self._said.put(("problem", f"Something went wrong ({type(e).__name__}: {e}).", traceback.format_exc()))

        threading.Thread(target=run, name="forge-work", daemon=True).start()

    def _listen(self):
        """On the window's thread: show what the working thread has said."""
        if self.closed:
            return
        try:
            while True:
                item = self._said.get_nowait()
                if item[0] == "words":
                    self.status.configure(text=str(item[1]) + "...")
                elif item[0] == "problem":
                    self.busy = None
                    self.tell(item[1], "bad")
                    if item[2]:
                        self.log.write(str(item[2]))
                    self.refresh()
                else:
                    self.busy = None
                    if item[1] is not None:
                        item[1](item[2])
                    self.refresh()
        except queue.Empty:
            pass
        self._timer = self.root.after(100, self._listen)

    # ---- the character
    def open_job(self):
        name = self.name.get().strip()
        if not name:
            self.tell("Give her a name first.", "warn")
            return
        try:
            self.job = self.forge.job(name)
        except ForgeError as e:
            self.tell(str(e), "bad")
            return
        job = self.job
        if not (job.folder / "job.json").is_file():
            job.save()
            self.tell(f"Started a new job for {job.name} (in jobs/{job.folder.name}).", "good")
        else:
            self.tell(f"Opened {job.name}'s job. {STAGE_WORDS[job.stage]}")
        self.description.delete("1.0", "end")
        self.description.insert("1.0", job.data.get("description", ""))
        credit = job.data.get("credit") or {}
        self.ai.set(bool(credit.get("ai", True)))
        for entry, value in ((self.made_with, credit.get("with", "")), (self.made_by, credit.get("by", ""))):
            entry.delete(0, "end")
            entry.insert(0, value)
        self.finished.set(bool(job.data.get("finished")))
        self._points = None
        self.sway.set(min((v for _, v in SWAYS), key=lambda v: abs(v - float(job.tweaks.get("sway", 1.0)))))
        self._show_prompt()
        self._show_job_picture()
        self.refresh()

    def _show_job_picture(self):
        job = self.job
        self.picture_words.configure(text=f"Her picture: {job.sketch.name}" if job.sketch else "No picture yet.")
        if job.stage in ("rigged", "packed") and (job.rig / "preview.png").is_file():
            self.show(job.rig / "preview.png", "Her rig, at rest.")
        elif job.data.get("drawing") and Path(job.data["drawing"]).is_file():
            self.show(job.data["drawing"], "Her drawing.")
        elif job.sketch:
            self.show(job.sketch, "What you gave.")

    def _keep_words(self):
        """Write what is typed in the window into the job."""
        job = self.job
        if job is None:
            return
        job.data["description"] = self.description.get("1.0", "end").strip()
        self._keep_credit(save=False)
        job.save()

    def _keep_credit(self, save=True):
        if self.job is not None:
            self.job.data["credit"] = {"ai": self.ai.on, "with": self.made_with.get().strip(),
                                       "by": self.made_by.get().strip()}
            if save:
                self.job.save()

    def _set_finished(self, on):
        if self.job is not None:
            self.job.data["finished"] = bool(on)
            self.job.save()
        self.refresh()

    def choose_picture(self):
        if self.job is None:
            return
        start = self.places.art if self.places.art.is_dir() else Path.home()
        path = filedialog.askopenfilename(parent=self.root, title="Choose her sketch or drawing", initialdir=str(start),
                                          filetypes=[("Pictures", "*.png *.jpg *.jpeg *.webp")])
        if not path or self.closed:
            return
        try:
            self.job.take_sketch(path)
        except ForgeError as e:
            self.tell(str(e), "bad")
            return
        self.tell(f"Took a copy of {Path(path).name} into her job (your own file is left as it is).")
        self._show_job_picture()
        self.refresh()

    # ---- step 1: the job sheet
    def _show_prompt(self):
        self.prompt.delete("1.0", "end")
        prompt = (self.job.data.get("prompt") or {}) if self.job else {}
        self.prompt.insert("1.0", prompt.get("draw", ""))

    def write_sheet(self):
        if self.job is None:
            return
        self._keep_words()
        job = self.job
        self.work("Writing the job sheet", lambda: self.forge.write_sheet(job), self._sheet_written)

    def _sheet_written(self, notes):
        for note in notes:
            self.tell(note)
        sheet_notes = (self.job.data.get("sheet") or {}).get("notes")
        if sheet_notes:
            self.tell("The secretary's notes: " + sheet_notes)
        self._show_prompt()

    def keep_prompt(self):
        if self.job is None or not self.job.data.get("prompt"):
            return
        from kaliburforge import secretary
        tags = [secretary.clean_tag(t) for t in self.prompt.get("1.0", "end").replace("\n", ",").split(",")]
        kept = [t for t in tags if t and not secretary.barred(t)]
        dropped = [t for t in tags if t and secretary.barred(t)]
        self.job.data["prompt"]["draw"] = ", ".join(kept)
        self.job.note("The words for the drawing model were changed by hand.")
        self._show_prompt()
        said = "Kept your changes."
        if dropped:
            said += f" Left out: {', '.join(dropped)}."
            if any(secretary.minor(t) for t in dropped):
                said += " KaliburForge does not make characters who are minors."
        self.tell(said, "warn" if dropped else None)

    # ---- step 2: gate 1
    def draw(self, another=False):
        if self.job is None:
            return
        self._keep_words()
        job = self.job
        self.work("Drawing her", lambda: self.forge.draw(job, another=another), self._drawn)

    def _drawn(self, result):
        path, notes = result
        for note in notes:
            self.tell(note)
        self._show_prompt()
        self.show(path, "Gate 1: is this her? Approve it, or send it back with a note.")
        self.tell("Her drawing is up for you to look at (gate 1).", "good")

    def send_back(self):
        note = self.note.get().strip()
        if self.job is None or not note:
            self.tell("Write what should change in the box first (for example: longer hair, no hat).", "warn")
            return
        job = self.job
        self.work("Mending the job sheet and drawing her again", lambda: self.forge.send_back(job, note), self._drawn)

    def approve(self):
        if self.job is None:
            return
        try:
            self.forge.approve(self.job)
        except (ForgeError, RigError) as e:
            self.tell(str(e), "bad")
            return
        self.tell("Gate 1: approved. Next: make her rig.", "good")
        self.refresh()

    # ---- step 3: gate 2
    def make_rig(self):
        if self.job is None:
            return
        self._keep_words()
        job = self.job
        self.work("Making her rig", lambda: self.forge.make_rig(job), self._rigged)

    def _rigged(self, made):
        for note in made.notes:
            self.tell(note)
        found = self.job.work / "2_found.jpg"
        self.show(found if found.is_file() else self.job.rig / "preview.png",
                  "What was found in her drawing: green and yellow, her eyes' openings; blue boxes, her irises; pink, "
                  "her mouth. Press \"Try her out\" to see her move.")
        self.tell("Her rig is made (gate 2). Try her out, then approve her, or send her back with a change.", "good")

    # gate 2, sent back: her eyes and mouth pointed out on her drawing, or her sway changed; then made again
    def start_pointing(self):
        if self.job is None or self.busy is not None or not self.job.approved.is_file():
            return
        if self._points is not None:                    # pressed again: never mind
            self._points = None
            self._show_job_picture()
            self.tell("Pointing was left off; nothing was changed.")
            self.refresh()
            return
        self._points = []
        self._show_pointing()
        self.tell("Point at her on the picture, three presses: " + ", then ".join(POINT_AT) + ".")
        self.refresh()

    def _show_pointing(self):
        """Her approved drawing, with a ring on each place pressed so far, and what to press next."""
        picture = imread(self.job.approved)[..., :3].copy()
        size = max(int(round(6 / max(self._fit(picture), 1e-6))), 3)
        for x, y in self._points:
            cv2.circle(picture, (int(x), int(y)), size, (0, 200, 0), max(size // 3, 1))
        marked = self.job.work / "pointing.png"
        imwrite(marked, picture)
        self.show(marked, f"Press on {POINT_AT[len(self._points)]}." if len(self._points) < 3 else "")

    @staticmethod
    def _fit(picture):
        h, w = picture.shape[:2]
        return min(SHOW[0] / w, SHOW[1] / h, 1.0)

    def _pressed_picture(self, event):
        if self._points is None or self.busy is not None or self.job is None:
            return
        self._points.append((event.x / self._scale, event.y / self._scale))
        if len(self._points) < 3:
            self._show_pointing()
            return
        points, self._points = self._points, None
        job = self.job
        self.work("Making her rig again with your marks", lambda: self.forge.send_rig_back(job, points=points),
                  self._rigged)

    def open_marker(self):
        """The marking window: her approved drawing, to zoom in on and draw boxes round her parts."""
        if self.job is None or self.busy is not None or not self.job.approved.is_file():
            return
        if self.marker is not None and not self.marker.closed:
            self.marker.top.lift()
            return
        job = self.job
        drawn = [k for k in (job.tweaks.get("drawn") or []) if k in (job.tweaks.get("marks") or {})]
        self.marker = Marker(self.root, self.theme, imread(job.approved), self._boxes_so_far(job),
                             lambda boxes: self._marked(job, boxes), name=job.name, own=drawn)
        self.tell("The marking window is open: draw a box round any part the finder got wrong.")

    @staticmethod
    def _boxes_so_far(job):
        """The boxes to begin from: the ones she drew herself, and for the rest what the finder saw last time."""
        import json
        drawn = job.tweaks.get("drawn") or []
        boxes = {k: list(v) for k, v in (job.tweaks.get("marks") or {}).items() if k in drawn}
        try:
            seen = json.loads((job.work / "marks.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            seen = {}
        for side in ("l", "r"):
            eye = (seen.get("eyes") or {}).get(side)
            box = eye.get("box") if isinstance(eye, dict) else eye
            if box and len(box) == 4:
                boxes.setdefault(f"eye_{side}", list(box))
            iris = eye.get("iris") if isinstance(eye, dict) else None
            if iris and len(iris) == 4:
                boxes.setdefault(f"iris_{side}", list(iris))
        if seen.get("mouth") and len(seen["mouth"]) == 4:
            boxes.setdefault("mouth", list(seen["mouth"]))
        if len(seen.get("ears") or []) == 2:
            for name, box in zip(("ear_l", "ear_r"), seen["ears"]):
                boxes.setdefault(name, list(box))
        return boxes

    def _marked(self, job, boxes):
        if self.closed or self.busy is not None or job is not self.job:
            return
        self._points = None
        self.work("Making her rig again with your boxes", lambda: self.forge.send_rig_back(job, boxes=boxes),
                  self._rigged)

    def forget_marks(self):
        if self.job is None or not self.job.tweaks.get("marks"):
            return
        job = self.job
        self.work("Making her rig again without your marks", lambda: self.forge.send_rig_back(job, forget_marks=True),
                  self._rigged)

    def set_sway(self, share):
        if self.job is None or self.busy is not None or not self.job.approved.is_file():
            return
        job = self.job
        self.work("Making her rig again with that sway", lambda: self.forge.send_rig_back(job, sway=share),
                  self._rigged)

    def try_out(self):
        if self.job is None or not (self.job.rig / "rig.json").is_file():
            return
        try:
            self.launch([sys.executable, "-m", "kalibur2d_app", "--home", str(self.places.home), "--try", "--rig",
                         str(self.job.rig)], cwd=str(ROOT))
            self.tell("Opened her in KaliburOfKuda, as a try-out (nothing you change there is kept). Move the mouse, "
                      "press Test talking, try the reactions; close it before you try her again.")
        except OSError as e:
            self.tell(f"KaliburOfKuda could not be opened ({e}).", "bad")

    def pack(self):
        if self.job is None:
            return
        try:
            target = self.forge.pack(self.job)
        except (ForgeError, RigError, OSError) as e:
            self.tell(str(e), "bad")
            return
        self.tell(f"Gate 2: approved. She is in {target}. In KaliburOfKuda, press \"Choose rig folder...\" and pick "
                  "that folder.", "good")
        self.refresh()

    # ---- what is set up
    def check(self):
        self.work("Looking at what is set up", lambda: self.forge.report()[0], self._checked)

    def _checked(self, lines):
        for ok, said in lines:
            self.tell(("  ok   " if ok else "  --   " if ok is False else "       ") + said,
                      "bad" if ok is False else None)
        self.tell(ready_words(lines))

    def choose_llama(self):
        path = filedialog.askopenfilename(parent=self.root, title="Choose llama-server (llama-server.exe)",
                                          filetypes=[("llama-server", "llama-server*"), ("Programs", "*.exe")])
        if path and not self.closed:
            self.forge.settings.set("llama_server", path)
            self.tell(f"llama-server: {path}")

    def _use(self, key, on):
        self.forge.settings.set(key, bool(on))

    # ---- running and closing
    def run(self):
        self.root.mainloop()

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.marker is not None:
            self.marker.close()
        try:
            self.root.after_cancel(self._timer)
        except Exception:
            pass
        self.forge.close()
        self.theme.release()
        try:
            self.root.destroy()
        except Exception:
            pass
