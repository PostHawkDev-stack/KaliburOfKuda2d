# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The program while it runs: what happens each picture, and what the control window's buttons do.

Each picture (FrameLoop calls tick):
  1. the inputs write the avatar's dials (the mouse, your microphone and the pretend voice today; later hotkeys
     and other programs);
  2. the avatar moves on and draws (kalibur.Avatar.update, then render);
  3. the outputs show the picture (the output window today; later a see-through window and Spout2).
A problem while drawing is written to logs/kalibur.log and shown in the control window; after five in a row the
program stops drawing (instead of filling the log) until the rig is opened again.

Rigs open on their own thread (loader.py), so the windows keep moving while a big rig gets ready; the rig that
was showing stays until the new one is ready. Rigs are made by KaliburForge, the maker, which is a program of its
own: "Make a character..." opens it.
"""
import re
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser, filedialog

from kalibur2d import Avatar, __version__
from kalibur2d.avatar import STANDARD_NAMES
from kalibur2d.vowels import shape_of as vowel_shape
from kalibur2d.dials import PANEL, REMOTE
from kalibur2d.moods import MoodPlayer

from . import screen
from .control_window import ControlPanel
from .frameloop import FrameLoop
from .inputs.hotkeys import DEFAULTS, Hotkeys
from .inputs.microphone import Microphone
from .inputs.mouse import MouseLook
from .inputs.pretend_voice import PretendVoice
from .inputs.remote import RemoteControl
from .loader import RigLoader
from .logbook import Logbook
from .outputs.seethrough import SeeThroughWindow
from .outputs.spout import Spout2
from .outputs.window import OutputWindow
from .settings import Settings
from .theme import BG, Theme

TALK_SECONDS = 6.0
REMOTE_COMMANDS = ["hello", "status", "react", "mood", "talk", "voice", "dial", "thinking"]
ERRORS_IN_A_ROW = 5
_GEOMETRY = re.compile(r"^(\d+)x(\d+)\+?(-?\d+)\+?(-?\d+)$")


class App:
    def __init__(self, places, hidden=False, save=True, draw_hidden=False, opener=None, microphone=None,
                 seethrough=None, spout=None, hotkeys=None, remote=None):
        """hidden: no window shows (--check, tests). save: settings are saved (not in a --check run).
        draw_hidden: draw into the output window even while it is hidden (--check, tests).
        microphone: a Microphone to use (the tests give one with a pretend sound card). A hidden run never
        starts listening by itself, even when the microphone was left on.
        seethrough, spout: the see-through window and the Spout2 sender to use (the tests give pretend ones).
        A hidden run never switches them on by itself either.
        hotkeys, remote: the hotkeys and the remote control to use (the tests give their own); the same."""
        self.places = places
        self.hidden = bool(hidden)
        self.draw_hidden = bool(draw_hidden)
        self.settings = Settings(places.settings, save=save)
        self.log = Logbook(places.log)
        self.root = tk.Tk()
        self.root.title("KaliburOfKuda")
        self.root.configure(bg=BG)
        if self.hidden:
            self.root.withdraw()
        self.theme = Theme(self.root)
        self.avatar = None
        self.loading = None                 # the folder being opened now
        self.wanted = ""                    # the folder asked for at the start
        self.problem = ""                   # why the last rig could not be opened
        self.notice = ""                    # why drawing stopped, or the last problem in the windows
        self.thinking = False
        self.drawn = 0
        self.errors = 0
        self.stopped = False
        self.closed = False
        self.exit_code = 0
        self.draw_ms = self.show_ms = 0.0
        self._timers = {}
        self.area = screen.desktop_area()
        self.opener = opener or Avatar.open
        self.loader = RigLoader(self.opener)
        s = self.settings
        self.output = OutputWindow(self.root, s.get("background"), place=self._on_screen(s.get("output_place")),
                                   on_close=self._output_closed)
        if self.hidden or not s.get("output_window"):
            self.output.hide()
        self.pretend = PretendVoice()
        self.mouse = MouseLook(self.root.winfo_pointerxy, self._face_on_screen, self._reach)
        self.mouse.enabled = s.get("follow_mouse")
        self.mic = microphone or Microphone(python=sys.executable)
        self.mic.choice = s.get("mic_name")
        self.mic.set_boost(s.get("mic_boost"))
        self.mic.set_vowels(s.get("mic_vowels"))
        self.inputs = [self.mouse, self.mic, self.pretend]     # the pretend voice last: while it talks, it counts
        self.seethrough = seethrough or SeeThroughWindow()
        self.seethrough.on_close = self._seethrough_closed
        self.seethrough.on_moved = self._seethrough_moved
        self.seethrough.topmost = s.get("seethrough_top")
        self.spout = spout or Spout2(python=sys.executable)
        self.spout.sender_name = s.get("spout_name")
        self.spout.straight = s.get("spout_straight")
        self.outputs = [self.output, self.seethrough, self.spout]
        self.moods = MoodPlayer()
        self.hotkeys = hotkeys or Hotkeys()
        self.hotkeys.do = self.do_action
        self.hotkeys.set_keys(s.get("hotkeys") or {})
        self.remote = remote or RemoteControl(port=s.get("remote_port"))
        self.remote.handle = self.remote_command
        self.later = []
        self.loop = FrameLoop(self.root.after, self.root.after_cancel, self.tick, fps=s.get("fps"))
        self.panel = ControlPanel(self.root, self.theme, self)
        place = self._on_screen(s.get("panel_place"))
        if place is not None:
            self.root.geometry(f"+{place[0]}+{place[1]}")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.report_callback_exception = self._window_problem
        for note in s.notes:
            self.log.write(note)

    def _window_problem(self, kind, value, trace):
        """A problem in something the windows called (a button, a timer). Without a console window there is
        nowhere else to see it, so it goes to the log and the control window."""
        self.log.problem("Something went wrong in the window.", value)
        self.notice = f"Something went wrong ({kind.__name__}: {value}). logs/kalibur.log has the details."
        try:
            self.panel.refresh_status()
        except Exception:
            pass

    # ---- starting and stopping
    def start(self, rig=None, connect=False):
        """connect: started by another program (PostHawk) to show her: Spout2 and Other programs come on (and
        stay on, as if switched on in the control window)."""
        self.log.write(f"KaliburOfKuda {__version__} started (Python {sys.version.split()[0]}).")
        if connect:
            self.settings.set("spout_on", True)
            self.settings.set("remote_on", True)
            self.log.write("Started by another program: Spout2 and Other programs switched on.")
        self.wanted = str(rig or self.settings.get("rig") or self.default_rig() or "")
        if self.wanted:
            self.open_rig(self.wanted)
        if not self.hidden:
            if self.settings.get("mic_on"):
                self.set_mic(True)
            if self.settings.get("seethrough_on"):
                self.set_seethrough(True)
            if self.settings.get("spout_on"):
                self.set_spout(True)
            if self.settings.get("hotkeys_on"):
                self.set_hotkeys(True)
            if self.settings.get("remote_on"):
                self.set_remote(True)
        self.loop.start()
        self._after("second", 1000, self._each_second)

    def run(self):
        self.root.mainloop()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.loop.stop()
        for timer in list(self._timers.values()):
            try:
                self.root.after_cancel(timer)
            except tk.TclError:
                pass
        self._timers.clear()
        places = {}
        try:
            out = self.output.place()
            if out is not None and self.settings.get("output_window") and not self.hidden:
                places["output_place"] = out
            found = _GEOMETRY.match(str(self.root.geometry()))
            if found and not self.hidden:
                places["panel_place"] = [int(found.group(3)), int(found.group(4))]
        except tk.TclError:
            pass
        if places:
            self.settings.update(**places)
        if self.avatar is not None:
            for source in self.inputs:
                source.stop(self.avatar.dials)
        self._let_go(self.avatar)
        try:
            if self.seethrough.visible and not self.hidden:
                self.settings.set("seethrough_place", self.seethrough.place())
        except Exception:
            pass
        self.mic.close()
        self.hotkeys.close()
        self.remote.close()
        self.spout.close()
        self.seethrough.close()
        self.output.close()
        self.theme.release()                    # fonts given back here, on the window thread (theme.py says why)
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        self.log.write("Closed.")

    def check_and_close(self, timeout=30.0):
        """For --check: watch until the rig is open and a few pictures are drawn (or it fails), then close and
        say how it went."""
        started = time.monotonic()

        def look():
            waited = time.monotonic() - started
            words = None
            if self.wanted and self.avatar is not None and self.drawn >= 10:
                w, h = self.avatar.size
                words = (f"KaliburOfKuda started, opened {self.avatar.info.describe()} It drew {self.drawn} pictures "
                         f"of {w} x {h} ({self.draw_ms:.1f} ms to draw and {self.show_ms:.1f} ms to show each, "
                         f"shown as {self.output.maker.way}) and closed normally.")
            elif self.wanted and self.problem and self.loading is None:
                words, self.exit_code = f"KaliburOfKuda started, but the rig could not be opened: {self.problem}", 1
            elif not self.wanted and waited >= 1.0:
                words = "KaliburOfKuda started and closed normally (no rig was chosen, so nothing was drawn)."
            elif waited > timeout:
                words, self.exit_code = f"KaliburOfKuda started, but the rig was not ready after {timeout:.0f} seconds.", 1
            if words is None:
                self._after("check", 100, look)
                return
            print(words)
            self.log.write("Check: " + words)
            self.close()

        self._after("check", 100, look)

    # ---- timers that end when the program closes
    def _after(self, key, ms, func):
        if self.closed:
            return
        old = self._timers.pop(key, None)
        if old is not None:
            self.root.after_cancel(old)
        self._timers[key] = self.root.after(ms, lambda: self._fire(key, func))

    def _fire(self, key, func):
        self._timers.pop(key, None)
        if not self.closed:
            func()

    def _each_second(self):
        self.panel.refresh_status()
        self.panel.refresh_mic()
        self.panel.show_outputs()
        self._after("second", 1000, self._each_second)

    # ---- each picture
    def tick(self, dt):
        if self.closed:
            return
        now = time.monotonic()
        if self.remote.enabled:
            self.remote.poll(now)                   # other programs' commands, even with no rig open
        avatar = self.avatar
        if avatar is None or self.stopped:
            return
        try:
            for source in self.inputs:
                if source.enabled:
                    source.poll(now, avatar.dials)
            self.moods.update(now, avatar.dials, avatar.trigger, avatar.reactions)
            self.panel.show_meter(self.mic.level if self.mic.enabled else 0.0)
            t0 = time.perf_counter()
            avatar.update(dt)
            wanted = self._outputs_wanting_pictures()
            if wanted:
                frame = avatar.render()
                t1 = time.perf_counter()
                for output in wanted:
                    output.show(frame)
                t2 = time.perf_counter()
                self.draw_ms += ((t1 - t0) * 1000 - self.draw_ms) * (0.1 if self.drawn else 1.0)
                self.show_ms += ((t2 - t1) * 1000 - self.show_ms) * (0.1 if self.drawn else 1.0)
                self.drawn += 1
            self.errors = 0
        except Exception as e:
            self.errors += 1
            self.log.problem("Something went wrong while drawing.", e)
            if self.errors >= ERRORS_IN_A_ROW:
                self.stopped = True
                self.notice = ("Drawing stopped after five problems in a row (logs/kalibur.log says what went wrong). "
                               "Press \"Open it again\" to try again.")
                self.panel.refresh()

    # ---- rigs
    def _let_go(self, avatar):
        """An avatar that will not be drawn again gives back what it holds (its place on the graphics card)."""
        close = getattr(avatar, "close", None)
        if close is None:
            return
        try:
            close()
        except Exception as e:
            self.log.problem("Something went wrong while letting go of the rig before.", e)

    def default_rig(self):
        """The default character that comes with the program (default/<name>/), if there is one: she is opened
        when no rig has been chosen yet."""
        try:
            for folder in sorted(self.places.default.iterdir()):
                if (folder / "rig.json").is_file():
                    return str(folder)
        except OSError:
            pass
        return ""

    def open_rig(self, folder):
        folder = str(folder)
        self.loading = folder
        self.problem = ""
        s = self.settings
        self.loader.start(folder, height=s.get("height"), liveliness=s.get("liveliness"), card=s.get("card"))
        self.log.write(f"Opening the rig in \"{folder}\"...")
        self.panel.refresh()
        self._after("loader", 100, self._watch_loader)

    def _watch_loader(self):
        result = self.loader.poll()
        if result is not None:
            self._opened(result)
        elif self.loader.busy:
            self._after("loader", 100, self._watch_loader)

    def _opened(self, result):
        self.loading = None
        if result.avatar is not None:
            self._let_go(self.avatar)
            self.avatar = result.avatar
            self.problem = self.notice = ""
            self.stopped = False
            self.errors = 0
            if self.thinking:
                self.avatar.dials.write("thinking", 1.0, by="panel", priority=PANEL)
            self.settings.set("rig", result.folder)
            w, h = self.avatar.size
            self.log.write(f"Opened {self.avatar.info.describe()} Ready in {result.seconds:.1f} s, drawn {w} x {h}.")
            for note in self.avatar.info.notes:
                self.log.write("Note: " + note)
        else:
            self.problem = result.problem
            self.log.problem(f"The rig in \"{result.folder}\" could not be opened: {result.problem}"
                             + (f"\n{result.details}" if result.details else ""))
        self.panel.refresh()

    def choose_rig(self):
        current = self.settings.get("rig")
        start = str(Path(current).parent) if current else str(
            self.places.rigs if self.places.rigs.is_dir() else Path.home())
        folder = filedialog.askdirectory(parent=self.root, title="Choose a rig folder (the folder that holds rig.json: "
                                         "KaliburForge puts them in rigs\\<name>)", initialdir=start, mustexist=True)
        if folder and not self.closed:
            self.open_rig(folder)

    def reload_rig(self):
        folder = self.settings.get("rig")
        if folder:
            self.open_rig(folder)

    # ---- making a character: KaliburForge, the maker, is a program of its own
    def open_forge(self):
        """Open KaliburForge beside this program (the same Python, the same folder)."""
        import subprocess
        from .paths import ROOT
        try:
            subprocess.Popen([sys.executable, "-m", "kaliburforge_app", "--home", str(self.places.home)], cwd=str(ROOT))
            self.log.write("Opened KaliburForge.")
        except OSError as e:
            self.log.problem("KaliburForge could not be opened.", e)
            self.notice = f"KaliburForge could not be opened ({e})."
            self.panel.refresh_status()

    def trigger(self, what):
        if self.avatar is not None and what in self.avatar.reactions:
            self.avatar.trigger(what)

    def test_talk(self):
        self.pretend.start(time.monotonic(), seconds=TALK_SECONDS)

    def set_mic(self, on):
        """Listen to the microphone (on) or stop. Saved, so it listens again next time."""
        on = bool(on)
        if on and not self.mic.turn_on():
            on = False
            self.log.write("The microphone cannot be switched on: " + self.mic.problem)
        elif on:
            self.log.write(f"Listening to {self.mic.chosen_words()}.")
        else:
            self.mic.turn_off(self.avatar.dials if self.avatar is not None else None)
        self.settings.set("mic_on", on)
        self.panel.show_mic(on)
        self.panel.refresh_mic()
        return on

    def next_mic(self):
        """Choose the next microphone: Windows' default one, then each one Windows has (listed again each time,
        so one plugged in a moment ago is there)."""
        names = [""] + self.mic.names()
        now = self.mic.choice
        at = next((i for i, n in enumerate(names) if n and now and n.lower() == now.lower()), 0 if not now else -1)
        choice = names[(at + 1) % len(names)] if at >= 0 else ""
        self.mic.use(choice)
        self.settings.set("mic_name", choice)
        if self.mic.enabled:
            self.log.write(f"Listening to {self.mic.chosen_words()} now.")
        self.panel.refresh_mic()

    def set_mic_boost(self, db):
        self.mic.set_boost(self.settings.set("mic_boost", db))

    def set_mic_vowels(self, on):
        """The mouth takes the shape of the vowels the microphone hears, or not (saved)."""
        on = self.settings.set("mic_vowels", bool(on))
        self.mic.set_vowels(on, self.avatar.dials if self.avatar is not None else None)
        self.panel.refresh_mic()

    # ---- moods, hotkeys, other programs
    def set_mood(self, name):
        """Choose a mood by name, or None for no mood (it fades in and out)."""
        self.moods.choose(name, time.monotonic())
        self.panel.show_mood()

    def do_action(self, action):
        """Do what a hotkey stands for (inputs/hotkeys.py, ACTIONS)."""
        kind, _, what = action.partition(":")
        if kind == "react":
            self.trigger(what)
        elif kind == "mood":
            self.set_mood(None if what == "none" else what)
        elif action == "talk":
            self.test_talk()
        elif action == "thinking":
            self.set_thinking(not self.thinking)
            self.panel.show_thinking(self.thinking)
        elif action == "mic":
            self.set_mic(not self.mic.enabled)
        elif action == "seethrough":
            self.set_seethrough(not self.seethrough.visible)

    def set_hotkeys(self, on):
        """Global hotkeys on or off. Saved."""
        on = bool(on)
        if on and not self.hotkeys.turn_on():
            on = False
            self.log.write("The hotkeys cannot be switched on: " + (self.hotkeys.problem or
                                                                    "; ".join(self.hotkeys.troubles.values())))
        elif not on:
            self.hotkeys.turn_off()
        else:
            for why in self.hotkeys.troubles.values():
                self.log.write("A hotkey could not be had: " + why)
        self.settings.set("hotkeys_on", on)
        self.panel.show_controls()
        return on

    def change_hotkeys(self, keys):
        """Use new hotkeys ({action: text}). Gives back {action: why} for those that could not be read."""
        wrong = self.hotkeys.set_keys(keys)
        changed = {a: t for a, t in self.hotkeys.keys.items() if t != DEFAULTS.get(a, "")}
        self.settings.set("hotkeys", changed or None)
        self.panel.show_controls()
        return wrong

    def set_remote(self, on, port=None):
        """Let other programs on this computer drive it (on) or not. Saved."""
        on = bool(on)
        if port is not None:
            self.remote.turn_off(self.avatar.dials if self.avatar is not None else None)
            self.settings.set("remote_port", port)
            self.remote.port = self.settings.get("remote_port")
        if on and not self.remote.turn_on():
            on = False
            self.log.write("Other programs cannot connect: " + self.remote.trouble)
        elif on:
            self.log.write(f"Other programs on this computer can connect on port {self.remote.port}.")
        else:
            self.remote.turn_off(self.avatar.dials if self.avatar is not None else None)
        self.settings.set("remote_on", on)
        self.panel.show_controls()
        return on

    def remote_command(self, command, now):
        """One command from another program (docs/REMOTE_CONTROL.md). Gives back the answer; ValueError with
        plain words for a command that cannot be done."""
        do = command.get("do")
        avatar = self.avatar

        def need_rig():
            if avatar is None:
                raise ValueError("No rig is open yet.")
            return avatar

        def number(key, lowest, highest, default=None):
            value = command.get(key, default)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f'"{key}" must be a number from {lowest:g} to {highest:g}.')
            value = float(value)
            if not lowest <= value <= highest:
                raise ValueError(f'"{key}" must be a number from {lowest:g} to {highest:g}.')
            return value

        if do in ("hello", "status"):
            answer = {"program": "KaliburOfKuda", "version": __version__, "commands": REMOTE_COMMANDS,
                      "moods": self.moods.names(), "mood": self.moods.current.name if self.moods.current else None,
                      "rig": avatar.info.name if avatar is not None else None,
                      "reactions": list(avatar.reactions) if avatar is not None else []}
            if do == "status" and avatar is not None:
                answer["dials"] = {n: {"value": round(avatar.dials.value(n), 4), "lowest": d.lowest, "rest": d.rest,
                                       "highest": d.highest, "about": d.about}
                                   for n, d in ((n, avatar.dials.dial(n)) for n in avatar.dials.names())}
            return answer
        if do == "react":
            name = command.get("name")
            if name not in need_rig().reactions:
                raise ValueError(f'"{name}" is not one of its reactions ({", ".join(avatar.reactions)}).')
            avatar.trigger(name)
            return {}
        if do == "mood":
            self.set_mood(command.get("name"))
            return {"mood": self.moods.current.name if self.moods.current else None}
        if do == "talk":
            self.pretend.start(now, seconds=number("seconds", 0.1, 60, 3.0))
            return {}
        if do == "voice":
            level = number("level", 0, 1)
            hold = number("hold", 0.05, 5, 0.3)
            shape = None
            if command.get("vowel") is not None:
                try:
                    shape = vowel_shape(command.get("vowel"))
                except ValueError as e:
                    raise ValueError(f'"vowel" is one of a, e, i, o, u ({e})') from None
            dials = need_rig().dials
            dials.write("voice", level, by=self.remote.name, priority=REMOTE, hold=hold)
            dials.write("speaking", 1.0 if level >= self.mic.gate.threshold else 0.0, by=self.remote.name,
                        priority=REMOTE, hold=max(hold, 0.4))
            if shape is not None:
                dials.write("vowel_open", shape[0], by=self.remote.name, priority=REMOTE, hold=max(hold, 0.4))
                dials.write("vowel_wide", shape[1], by=self.remote.name, priority=REMOTE, hold=max(hold, 0.4))
            return {}
        if do == "dial":
            dials = need_rig().dials
            name = command.get("name")
            if not isinstance(name, str) or name not in dials:
                raise ValueError(f'There is no dial called "{name}". There are: {", ".join(dials.names())}.')
            if command.get("release"):
                dials.release(name, self.remote.name)
                return {}
            mode = command.get("mode", "set")
            if mode not in ("set", "add"):
                raise ValueError('"mode" is "set" or "add".')
            dials.write(name, number("value", -1e6, 1e6), by=self.remote.name, priority=REMOTE, mode=mode,
                        hold=number("hold", 0, 60, 2.0))
            return {"value": round(dials.value(name), 4)}
        if do == "thinking":
            on = command.get("on")
            if not isinstance(on, bool):
                raise ValueError('"on" must be true or false.')
            self.set_thinking(on)
            self.panel.show_thinking(on)
            return {}
        raise ValueError(f'"{do}" is not a command. The commands are: {", ".join(REMOTE_COMMANDS)}.')

    def set_thinking(self, on):
        self.thinking = bool(on)
        if self.avatar is not None:
            if self.thinking:
                self.avatar.dials.write("thinking", 1.0, by="panel", priority=PANEL)
            else:
                self.avatar.dials.release("thinking", "panel")

    def own_dials(self):
        """The open rig's own dials (not the ones every avatar has): [(name, lowest, rest, highest, about)]."""
        if self.avatar is None:
            return []
        board = self.avatar.dials
        return [(n, d.lowest, d.rest, d.highest, d.about) for n, d in ((n, board.dial(n)) for n in board.names())
                if n not in STANDARD_NAMES]

    def set_rig_dial(self, name, value):
        """A slider for one of the rig's own dials: held while away from its rest, let go back at its rest."""
        if self.avatar is None or name not in self.avatar.dials:
            return
        dial = self.avatar.dials.dial(name)
        if abs(float(value) - dial.rest) < 1e-9:
            self.avatar.dials.release(name, "panel")
        else:
            self.avatar.dials.write(name, float(value), by="panel", priority=PANEL)

    def set_liveliness(self, value):
        value = self.settings.set("liveliness", value)
        if self.avatar is not None:
            self.avatar.dials.write("liveliness", value, by="settings")

    def set_follow_mouse(self, on):
        self.mouse.enabled = self.settings.set("follow_mouse", bool(on))
        if not self.mouse.enabled and self.avatar is not None:
            self.mouse.stop(self.avatar.dials)

    def set_card(self, on):
        self.settings.set("card", bool(on))
        self.reload_rig()                       # which way it is drawn is chosen when a rig opens

    def set_output_window(self, on):
        on = self.settings.set("output_window", bool(on))
        self.output.open() if on else self.output.hide()
        self.panel.show_output_window(on)
        self.panel.refresh_status()

    def _outputs_wanting_pictures(self):
        wanted = [o for o in (self.seethrough, self.spout) if o.visible]
        if self.output.visible or self.draw_hidden:
            wanted.insert(0, self.output)
        return wanted

    def set_seethrough(self, on):
        """Show the see-through window (on) or not. Saved."""
        on = bool(on)
        if on and not self.seethrough.open(self._on_screen(self.settings.get("seethrough_place")),
                                           self.settings.get("seethrough_top")):
            on = False
            self.log.write("The see-through window cannot be shown: " + self.seethrough.problem)
        elif not on:
            self._remember_seethrough()
            self.seethrough.hide()
        self.settings.set("seethrough_on", on)
        self.panel.show_outputs()
        return on

    def set_seethrough_top(self, on):
        self.seethrough.set_topmost(self.settings.set("seethrough_top", bool(on)))
        self.panel.show_outputs()

    def _remember_seethrough(self):
        if self.seethrough.shown:
            place = self.seethrough.place()
            if place is not None:
                self.settings.set("seethrough_place", place)

    def _seethrough_moved(self):
        self._remember_seethrough()

    def _seethrough_closed(self):
        self._remember_seethrough()
        self.settings.set("seethrough_on", False)
        self.panel.show_outputs()

    def set_spout(self, on):
        """Send over Spout2 (on) or not. Saved."""
        on = bool(on)
        if on and not self.spout.open():
            on = False
            self.log.write("Spout2 cannot be switched on: " + self.spout.problem)
        elif on:
            self.log.write(f"Spout2 sends as \"{self.spout.sender_name}\".")
        else:
            self.spout.hide()
        self.settings.set("spout_on", on)
        self.panel.show_outputs()
        return on

    def set_spout_straight(self, on):
        self.spout.set_straight(self.settings.set("spout_straight", bool(on)))
        self.panel.show_outputs()

    def _output_closed(self):
        self.settings.set("output_window", False)
        self.panel.show_output_window(False)
        self.panel.refresh_status()

    def set_background(self, colour):
        colour = self.settings.set("background", colour)
        self.output.set_background(colour)
        self.panel.show_background(colour)

    def pick_background(self):
        chosen = colorchooser.askcolor(color=self.settings.get("background"), parent=self.root,
                                       title="The output window's background colour")
        if chosen and chosen[1] and not self.closed:
            self.set_background(chosen[1])

    def set_height(self, pixels):
        self.settings.set("height", pixels)
        self.reload_rig()

    def set_fps(self, fps):
        self.loop.set_fps(self.settings.set("fps", fps))

    # ---- where things are on the screen
    def _on_screen(self, place, size=(400, 400)):
        if place is None:
            return None
        return screen.keep_on_screen(place[0], place[1], size[0], size[1], self.area)

    def _face_on_screen(self):
        """Where the avatar's face is on the screen: in the output window if it shows, otherwise in the
        see-through window; None if neither shows it (then the mouse is not followed)."""
        if self.avatar is None:
            return None
        if self.output.visible:
            return self.output.face_on_screen(self.avatar.face_point())
        if self.seethrough.visible and self.seethrough.shown:
            return self.seethrough.face_on_screen(self.avatar.face_point())
        return None

    def _reach(self):
        return self.root.winfo_screenwidth() / 2, self.root.winfo_screenheight() / 2

    # ---- words for the control window: (text, colour)
    def rig_words(self):
        if self.avatar is not None:
            return self.avatar.info.describe(), "plain"
        if self.loading is not None:
            return "Opening the rig...", "soft"
        return ("No rig yet. Press \"Choose rig folder...\" and pick a character's folder (the one that holds "
                "rig.json), or \"Make a character...\" to make one from a drawing with KaliburForge.", "soft")

    def rig_note(self):
        if self.loading is not None:
            name = Path(self.loading).name or self.loading
            return f"Opening \"{name}\"... (a big rig takes a few seconds)", "soft"
        if self.problem:
            more = " The one before it stays on." if self.avatar is not None else ""
            return f"That rig could not be opened: {self.problem}{more}", "bad"
        if self.avatar is not None and self.avatar.info.notes:
            return " ".join(self.avatar.info.notes), "warn"
        return "", "soft"

    def status_words(self):
        if self.stopped or self.notice:
            return self.notice, "bad"
        if self.avatar is None:
            return "Waiting for a rig.", "soft"
        if not self._outputs_wanting_pictures():
            return ("Every output is off, so nothing is drawn. Switch on the output window, the see-through "
                    "window or Spout2."), "soft"
        if not self.drawn:
            return "Starting to draw...", "soft"
        words = (f"Drawing takes {self.draw_ms:.1f} ms and showing {self.show_ms:.1f} ms a picture; "
                 f"{self.loop.rate:.0f} pictures a second (of {self.loop.fps}).")
        if self.output.maker.note:
            words += " " + self.output.maker.note
        return words, "soft"
