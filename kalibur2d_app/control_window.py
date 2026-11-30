# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The control window: choose a rig, set off reactions, listen to the microphone and set up the outputs (the
output window, the see-through window, Spout2). Black, white text, in two columns so it fits a 1080p screen.

It only shows things and passes your presses on to the program (main.App); the program decides what happens.
"""
import tkinter as tk

from kalibur2d import STAGE, __version__
from kalibur2d.moods import BUILT_IN as MOODS

from .inputs.hotkeys import ACTIONS, DEFAULTS
from .theme import (BAD, BG, FG, FIELD, GOOD, LINE, SOFT, WARN, Choice, FlatButton, Slider, Switch, row,
                    section, words)

REACTIONS = (("blink", "Blink"), ("wink", "Wink"), ("twitch", "Twitch"), ("curious", "Curious"),
             ("happy", "Happy"), ("flutter", "Flutter"))
SIZES = ((540, "540"), (720, "720"), (900, "900"), (1080, "1080"), (1440, "1440"))
RATES = ((24, "24"), (30, "30"), (60, "60"))
BACKGROUNDS = (("Green", "#00FF00"), ("Blue", "#0000FF"), ("Magenta", "#FF00FF"), ("Black", "#000000"))
METER = (160, 12)                               # the microphone's level meter, in pixels
COLOURS = {"good": GOOD, "warn": WARN, "bad": BAD, "soft": SOFT, "plain": FG}


class ControlPanel:
    def __init__(self, root, theme, app):
        self.root, self.t, self.app = root, theme, app
        t, s = theme, app.settings
        frame = tk.Frame(root, bg=BG, padx=18, pady=14)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="KaliburOfKuda", font=t.big, bg=BG, fg=FG, anchor="w").pack(fill="x")
        words(frame, t, f"Version {__version__}, {STAGE}.", wrap=900)
        columns = tk.Frame(frame, bg=BG)
        columns.pack(fill="both", expand=True)
        left = tk.Frame(columns, bg=BG)
        left.pack(side="left", fill="y", anchor="n")
        right = tk.Frame(columns, bg=BG)
        right.pack(side="left", fill="y", anchor="n", padx=(28, 0))
        outer = self.outer = left

        section(outer, t, "RIG")
        self.rig_words = words(outer, t, "", FG, small=False)
        r = row(outer)
        FlatButton(r, t, "Choose rig folder...", app.choose_rig).pack(side="left")
        self.reload_button = FlatButton(r, t, "Open it again", app.reload_rig)
        self.reload_button.pack(side="left", padx=(8, 0))
        FlatButton(r, t, "Make a character...", app.open_forge).pack(side="left", padx=(8, 0))
        self.rig_note = words(outer, t, "")

        section(outer, t, "REACTIONS")
        r = row(outer)
        self.reaction_buttons = {}
        for name, label in REACTIONS:
            b = FlatButton(r, t, label, lambda n=name: app.trigger(n), small=True)
            b.pack(side="left", padx=(0, 5))
            self.reaction_buttons[name] = b
        r = row(outer)
        self.talk_button = FlatButton(r, t, "Test talking", app.test_talk, small=True)
        self.talk_button.pack(side="left")
        tk.Label(r, text="Thinking", font=t.small, bg=BG, fg=FG).pack(side="left", padx=(16, 6))
        self.thinking = Switch(r, t, False, app.set_thinking)
        self.thinking.pack(side="left")

        r = row(outer)
        tk.Label(r, text="Mood", font=t.small, bg=BG, fg=FG, anchor="w").pack(side="left", padx=(0, 8))
        self.moods = Choice(r, t, [("None", None)] + [(m.label, m.name) for m in MOODS], None, app.set_mood)
        self.moods.pack(side="left")

        section(outer, t, "MICROPHONE")
        r = row(outer)
        tk.Label(r, text="Listen", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.listen = Switch(r, t, False, app.set_mic)
        self.listen.pack(side="left")
        self.meter = tk.Canvas(r, width=METER[0], height=METER[1], bg=FIELD, highlightthickness=1,
                               highlightbackground=LINE, bd=0)
        self.meter.pack(side="left", padx=(12, 0))
        self.meter_bar = self.meter.create_rectangle(0, 0, 0, METER[1], fill=GOOD, outline="")
        self.meter_mark = self.meter.create_line(0, 0, 0, METER[1], fill=FG)
        self._meter_level = -1.0
        r = row(outer)
        tk.Label(r, text="Microphone", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.mic_name = tk.Label(r, text="", font=t.small, bg=BG, fg=FG, anchor="w")
        self.mic_name.pack(side="left")
        self.next_mic = FlatButton(r, t, "Next microphone", app.next_mic, small=True)
        self.next_mic.pack(side="left", padx=(10, 0))
        r = row(outer)
        tk.Label(r, text="Sensitivity (dB)", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.boost = Slider(r, t, -20.0, 20.0, 1.0, s.get("mic_boost"), app.set_mic_boost)
        self.boost.pack(side="left")
        words(outer, t, "Turn it up if the mouth hardly opens when you speak, down if it opens for room noise. "
                        "The white line on the meter is where it starts to count as speaking.")
        r = row(outer)
        tk.Label(r, text="Vowel shapes", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.vowels = Switch(r, t, s.get("mic_vowels"), app.set_mic_vowels)
        self.vowels.pack(side="left")
        tk.Label(r, text="the mouth takes each vowel's shape", font=t.small, bg=BG, fg=SOFT,
                 anchor="w").pack(side="left", padx=(10, 0))
        self.mic_words = words(outer, t, "")

        section(outer, t, "MOVEMENT")
        r = row(outer)
        tk.Label(r, text="Liveliness", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.liveliness = Slider(r, t, 0.0, 2.0, 0.1, s.get("liveliness"), app.set_liveliness)
        self.liveliness.pack(side="left")
        self.follow = self._switch_row("Follows the mouse", s.get("follow_mouse"), app.set_follow_mouse)
        self.card = self._switch_row("Drawn on the graphics card", s.get("card"), app.set_card)

        section(outer, t, "THIS RIG'S DIALS")
        self.rig_dials_box = tk.Frame(outer, bg=BG)
        self.rig_dials_box.pack(fill="x")
        self.rig_dial_sliders = {}
        self._rig_dials_shown = None

        outer = self.outer = right
        section(outer, t, "OUTPUT WINDOW")
        words(outer, t, "To capture it in OBS: add a Window Capture of \"KaliburOfKuda output\", then a Chroma Key "
                        "filter set to the background colour.")
        self.show_output = self._switch_row("Show it", s.get("output_window"), app.set_output_window)
        r = row(outer)
        tk.Label(r, text="Background", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.swatch = tk.Label(r, text="      ", bg=s.get("background"), highlightthickness=1, highlightbackground=LINE)
        self.swatch.pack(side="left", padx=(0, 6))
        FlatButton(r, t, "Pick...", app.pick_background, small=True).pack(side="left", padx=(0, 10))
        self.backgrounds = Choice(r, t, BACKGROUNDS, s.get("background"), app.set_background)
        self.backgrounds.pack(side="left")
        r = row(outer)
        tk.Label(r, text="Size (pixels tall)", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.sizes = Choice(r, t, [(label, px) for px, label in SIZES], s.get("height"), app.set_height)
        self.sizes.pack(side="left")
        r = row(outer)
        tk.Label(r, text="Pictures a second", font=t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
        self.rates = Choice(r, t, [(label, n) for n, label in RATES], s.get("fps"), app.set_fps)
        self.rates.pack(side="left")

        section(outer, t, "SEE-THROUGH WINDOW")
        words(outer, t, "Only the avatar, with soft edges, over your desktop. Drag it with the left mouse button.")
        self.show_seethrough = self._switch_row("Show it", False, app.set_seethrough)
        self.seethrough_top = self._switch_row("Always on top", s.get("seethrough_top"), app.set_seethrough_top)
        self.seethrough_words = words(outer, t, "")

        section(outer, t, "SPOUT2")
        words(outer, t, "Straight to OBS with its see-through parts, no Chroma Key. In OBS (with the free Spout2 "
                        "plugin): add a Spout2 Capture, pick \"" + app.spout.sender_name + "\", and set Composite "
                        "mode to Premultiplied Alpha.")
        self.show_spout = self._switch_row("Send", False, app.set_spout)
        self.spout_straight = self._switch_row("Straight colours", s.get("spout_straight"), app.set_spout_straight)
        words(outer, t, "Only for programs that want straight colours (then OBS's Composite mode: Default).")
        self.spout_words = words(outer, t, "")

        section(outer, t, "HOTKEYS AND OTHER PROGRAMS")
        r = row(outer)
        tk.Label(r, text="Hotkeys", font=t.small, bg=BG, fg=FG, width=22, anchor="w").pack(side="left")
        self.hotkeys_on = Switch(r, t, False, app.set_hotkeys)
        self.hotkeys_on.pack(side="left")
        FlatButton(r, t, "Change hotkeys...", self.open_hotkeys, small=True).pack(side="left", padx=(10, 0))
        self.hotkeys_words = words(outer, t, "")
        r = row(outer)
        tk.Label(r, text="Other programs", font=t.small, bg=BG, fg=FG, width=22, anchor="w").pack(side="left")
        self.remote_on = Switch(r, t, False, app.set_remote)
        self.remote_on.pack(side="left")
        tk.Label(r, text="Port", font=t.small, bg=BG, fg=FG).pack(side="left", padx=(10, 4))
        self.port = tk.Entry(r, width=7, font=t.small, bg=FIELD, fg=FG, insertbackground=FG, relief="flat")
        self.port.insert(0, str(s.get("remote_port")))
        self.port.pack(side="left")
        self.port.bind("<Return>", lambda e: self._new_port())
        self.port.bind("<FocusOut>", lambda e: self._new_port())
        self.remote_words = words(outer, t, "")
        words(outer, t, "PostHawk, a chat bot or a script on this computer can set off reactions, moods and the "
                        "mouth: docs/REMOTE_CONTROL.md, and tools/kalibur_remote.py to try it.")
        words(outer, t, "Characters are made from one drawing by KaliburForge (\"Make a character...\" above, or "
                        "Start KaliburForge.bat): docs/FORGE.md.", pady=(8, 0))
        self.editor = None

        self.status = words(outer, t, "", SOFT, pady=(16, 0))
        self.refresh()

    def _switch_row(self, label, on, on_change):
        r = row(self.outer)
        tk.Label(r, text=label, font=self.t.small, bg=BG, fg=FG, width=22, anchor="w").pack(side="left")
        switch = Switch(r, self.t, on, on_change)
        switch.pack(side="left")
        return switch

    # ---- keeping it up to date
    def refresh(self):
        app = self.app
        text, colour = app.rig_words()
        self.rig_words.configure(text=text, fg=COLOURS.get(colour, FG))
        note, colour = app.rig_note()
        self.rig_note.configure(text=note, fg=COLOURS.get(colour, SOFT))
        ready = app.avatar is not None
        for name, button in self.reaction_buttons.items():
            button.set_enabled(ready and name in app.avatar.reactions)
        self.talk_button.set_enabled(ready)
        self.reload_button.set_enabled(bool(app.settings.get("rig")) and app.loading is None)
        self.refresh_status()
        self.refresh_mic()
        self.show_outputs()
        self.show_controls()
        self.show_rig_dials()

    def show_rig_dials(self):
        """A slider for each of the open rig's own dials (its smile, brows, blush...)."""
        dials = tuple(self.app.own_dials())
        if dials == self._rig_dials_shown:
            return
        self._rig_dials_shown = dials
        for widget in self.rig_dials_box.winfo_children():
            widget.destroy()
        self.rig_dial_sliders = {}
        if not dials:
            words(self.rig_dials_box, self.t, "A rig can bring dials of its own (a smile, brows, a blush): "
                                              "they show here when it is open.")
            return
        for name, lowest, rest, highest, about in dials:
            r = row(self.rig_dials_box)
            tk.Label(r, text=name, font=self.t.small, bg=BG, fg=FG, width=16, anchor="w").pack(side="left")
            step = 0.05 if highest - lowest <= 4 else 0.5
            slider = Slider(r, self.t, lowest, highest, step, rest, lambda v, n=name: self.app.set_rig_dial(n, v))
            slider.pack(side="left")
            self.rig_dial_sliders[name] = slider
        words(self.rig_dials_box, self.t, "A slider holds its dial while it is away from its rest; back at its rest, "
                                          "moods and other programs can move it.")

    def refresh_status(self):
        text, colour = self.app.status_words()
        self.status.configure(text=text, fg=COLOURS.get(colour, SOFT))

    def refresh_mic(self):
        mic = self.app.mic
        self.mic_name.configure(text=mic.chosen_words())
        text, colour = mic.words()
        self.mic_words.configure(text=text, fg=COLOURS.get(colour, SOFT))
        self.listen.set(mic.enabled)
        self.vowels.set(mic.vowels)
        x = round(METER[0] * mic.gate.threshold)
        self.meter.coords(self.meter_mark, x, 0, x, METER[1])

    def show_outputs(self):
        """The see-through window's and Spout2's switches and words, as they are now."""
        app = self.app
        self.show_seethrough.set(app.seethrough.visible)
        self.seethrough_top.set(app.seethrough.topmost)
        text, colour = app.seethrough.words()
        self.seethrough_words.configure(text=text, fg=COLOURS.get(colour, SOFT))
        self.show_spout.set(app.spout.visible)
        self.spout_straight.set(app.spout.straight)
        text, colour = app.spout.words()
        self.spout_words.configure(text=text, fg=COLOURS.get(colour, SOFT))

    def show_mood(self):
        current = self.app.moods.current
        self.moods.set(current.name if current else None)

    def show_thinking(self, on):
        self.thinking.set(on)

    def show_controls(self):
        """The hotkeys' and other programs' switches and words, as they are now."""
        app = self.app
        self.hotkeys_on.set(app.hotkeys.enabled)
        text, colour = app.hotkeys.words()
        self.hotkeys_words.configure(text=text, fg=COLOURS.get(colour, SOFT))
        self.remote_on.set(app.remote.enabled)
        text, colour = app.remote.words()
        self.remote_words.configure(text=text, fg=COLOURS.get(colour, SOFT))
        if self.editor is not None:
            self.editor.show_troubles()

    def _new_port(self):
        text = self.port.get().strip()
        try:
            port = int(text)
            if not 1024 <= port <= 65535:
                raise ValueError
        except ValueError:
            self.remote_words.configure(text="The port is a whole number from 1024 to 65535.", fg=BAD)
            return
        if port != self.app.remote.port:
            self.app.set_remote(self.app.remote.enabled, port=port)

    def open_hotkeys(self):
        if self.editor is not None and self.editor.alive:
            self.editor.top.deiconify()
            self.editor.top.lift()
            return
        self.editor = HotkeyEditor(self.root, self.t, self.app)

    def show_mic(self, on):
        self.listen.set(on)

    def show_meter(self, level):
        """The meter: how open the mouth is asked to be, 0 to 1 (green while it counts as speaking)."""
        level = min(max(float(level), 0.0), 1.0)
        if abs(level - self._meter_level) < 0.01:
            return
        self._meter_level = level
        self.meter.coords(self.meter_bar, 0, 0, round(METER[0] * level), METER[1])
        self.meter.itemconfigure(self.meter_bar, fill=GOOD if level >= self.app.mic.gate.threshold else SOFT)

    def show_background(self, colour):
        self.swatch.configure(bg=colour)
        self.backgrounds.set(colour)

    def show_output_window(self, on):
        self.show_output.set(on)


class HotkeyEditor:
    """A small window: one line per action, its hotkey as text ("Ctrl+Alt+1"; empty for none)."""

    def __init__(self, root, theme, app):
        self.app, self.t = app, theme
        self.top = tk.Toplevel(root, bg=BG)
        self.top.title("KaliburOfKuda hotkeys")
        self.top.protocol("WM_DELETE_WINDOW", self.close)
        self.alive = True
        frame = tk.Frame(self.top, bg=BG, padx=18, pady=14)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Hotkeys", font=theme.bold, bg=BG, fg=FG, anchor="w").pack(fill="x")
        words(frame, theme, "Write each the way you would say it: Ctrl+Alt+1, Ctrl+Shift+F5, Alt+Num7. Leave one "
                            "empty for no hotkey. Ctrl, Alt, Shift and Win, with a letter, a digit, F1 to F24, "
                            "Num0 to Num9, Space, an arrow, Home, End, PageUp, PageDown, Insert, Delete or Pause.")
        self.entries, self.notes = {}, {}
        for action, label in ACTIONS:
            r = row(frame)
            tk.Label(r, text=label, font=theme.small, bg=BG, fg=FG, width=28, anchor="w").pack(side="left")
            entry = tk.Entry(r, width=18, font=theme.small, bg=FIELD, fg=FG, insertbackground=FG, relief="flat")
            entry.insert(0, app.hotkeys.keys.get(action, ""))
            entry.pack(side="left")
            note = tk.Label(r, text="", font=theme.small, bg=BG, fg=BAD, anchor="w")
            note.pack(side="left", padx=(8, 0))
            self.entries[action], self.notes[action] = entry, note
        r = row(frame)
        self.save_button = FlatButton(r, theme, "Use these", self.save)
        self.save_button.pack(side="left", pady=(10, 0))
        FlatButton(r, theme, "Back to the defaults", self.defaults).pack(side="left", padx=(8, 0), pady=(10, 0))
        FlatButton(r, theme, "Close", self.close).pack(side="left", padx=(8, 0), pady=(10, 0))
        self.summary = words(frame, theme, "", pady=(8, 0))
        self.show_troubles()

    def save(self):
        wrong = self.app.change_hotkeys({a: e.get() for a, e in self.entries.items()})
        for action, entry in self.entries.items():
            entry.delete(0, "end")
            entry.insert(0, self.app.hotkeys.keys.get(action, ""))
        self.show_troubles(wrong, saved=True)

    def defaults(self):
        for action, entry in self.entries.items():
            entry.delete(0, "end")
            entry.insert(0, DEFAULTS.get(action, ""))
        self.save()

    def show_troubles(self, wrong=None, saved=False):
        if not self.alive:
            return
        wrong = dict(wrong or {})
        troubles = self.app.hotkeys.troubles
        for action, note in self.notes.items():
            note.configure(text=wrong.get(action) or troubles.get(action, ""))
        if wrong:
            self.summary.configure(text="Some could not be read; they keep their old hotkey.", fg=BAD)
        elif troubles:
            self.summary.configure(text="Some are used by another program (see beside them).", fg=WARN)
        elif saved:
            self.summary.configure(text="Saved.", fg=GOOD)

    def close(self):
        self.alive = False
        try:
            self.top.destroy()
        except tk.TclError:
            pass
