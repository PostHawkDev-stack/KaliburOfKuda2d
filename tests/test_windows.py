# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The control window, the output window and the whole program running (kalibur2d_app).

Uses the real window toolkit when this computer has one and a screen (the windows stay hidden), otherwise the
stand-in in tests/support/faketk. The checks that open a rig use the made-up test critter and need numpy and
OpenCV."""
import gc
import io
import socket
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

tk, REAL = support.window_toolkit()
print("Using the real window toolkit." if REAL else "Using the stand-in for the window toolkit (no screen here).")

from kalibur2d_app import screen  # noqa: E402
from kalibur2d_app.paths import Places  # noqa: E402

if support.DRAWS:
    from kalibur2d_app import app as app_module  # noqa: E402
    from kalibur2d_app import main as main_module  # noqa: E402
    from support import critter, fakeoutputs, fakesound  # noqa: E402
    from kalibur2d_app.outputs.seethrough import SeeThroughWindow  # noqa: E402
    from kalibur2d_app.outputs.spout import Spout2  # noqa: E402
    from kalibur2d_app.inputs import hotkeys as hk  # noqa: E402
    from kalibur2d_app.inputs.hotkeys import Hotkeys  # noqa: E402
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import kalibur_remote  # noqa: E402
    from kalibur2d_app.inputs.microphone import Microphone  # noqa: E402


def click(widget):
    """Press a button as a mouse click would. The stand-in gets a real "<Button-1>" event. The real window
    toolkit drops mouse events aimed at windows that are not on screen (these tests keep them hidden), so
    there the click goes through the toolkit's own queue instead, after checking the button really listens
    to the left mouse button."""
    if REAL:
        assert widget.bind("<Button-1>"), "the button listens to the left mouse button"
        widget.after_idle(widget._click)
        widget.update()
    else:
        widget.event_generate("<Button-1>")


def where_is(thread):
    """The lines of code a thread is running right now (for a failure message)."""
    import traceback
    frame = sys._current_frames().get(getattr(thread, "ident", None))
    return "".join(traceback.format_stack(frame)) if frame is not None else "(not running)"


def slide(slider, value):
    """Move a slider. The real window toolkit only tells a slider's owner about a new value when it redraws
    the slider, which it skips for windows that are not on screen; so there the tests pass the value on."""
    slider.set(value)
    if REAL:
        slider._moved(str(slider.get()))


def second_rig():
    """Another copy of the critter, called something else (to see the program change rigs)."""
    import json
    import shutil
    folder = Path(tempfile.mkdtemp()) / "second"
    shutil.copytree(critter.rig(), folder)
    meta = json.loads((folder / "rig.json").read_text(encoding="utf-8"))
    meta["name"] = "Second critter"
    (folder / "rig.json").write_text(json.dumps(meta), encoding="utf-8")
    return folder


def pump(app, seconds, until=None):
    """Let the program run for a while (or until `until()` is true)."""
    end = time.monotonic() + seconds
    while time.monotonic() < end and not app.closed:
        app.root.update()
        if until is not None and until():
            return True
        time.sleep(0.005)
    return until() if until is not None else True


_PLACES = Places.__init__


def setUpModule():
    """The checks run in a made-up home, and must find the same there whether or not a default character has been
    put beside the program: within these checks her folder is looked for in that home (where there is none)."""
    def made_up(self, home=None):
        _PLACES(self, home)
        if home:
            self.default = self.home / "default"
    Places.__init__ = made_up


def tearDownModule():
    Places.__init__ = _PLACES


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Program(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.errors = []
        self.addCleanup(gc.collect)             # runs last: whatever the test left over is cleared on this thread

    def make(self, microphone=None, seethrough=None, spout=None, hotkeys=None, remote=None):
        app = app_module.App(Places(self.home), hidden=True, draw_hidden=True, microphone=microphone,
                             seethrough=seethrough, spout=spout, hotkeys=hotkeys, remote=remote)
        app.root.report_callback_exception = lambda kind, value, trace: self.errors.append(value)
        self.addCleanup(app.close)
        return app

    def opened(self, app, folder, seconds=20):
        app.open_rig(folder)
        self.assertTrue(pump(app, seconds, lambda: app.loading is None and app.avatar is not None
                             and app.avatar.info.folder == str(folder)), app.problem or "the rig did not open")

    def test_without_a_rig_it_waits_and_says_what_to_do(self):
        app = self.make()
        app.start()
        pump(app, 0.3)
        self.assertIn("No rig yet", app.rig_words()[0])
        self.assertEqual(app.status_words()[0], "Waiting for a rig.")
        self.assertFalse(app.panel.reaction_buttons["blink"].enabled, "nothing to blink yet")
        self.assertFalse(app.panel.reload_button.enabled)
        app.close()
        self.assertEqual(self.errors, [])

    def test_a_rig_opens_moves_and_every_button_does_its_job(self):
        app = self.make()
        folder = critter.rig()
        app.start(rig=str(folder))
        self.assertTrue(pump(app, 20, lambda: app.avatar is not None and app.drawn >= 5), app.problem)
        w, h = app.avatar.size
        self.assertEqual(h, 720, "drawn at the size in the settings")
        self.assertEqual((app.output.photo.width(), app.output.photo.height()), (w, h), "the window shows it")
        self.assertIn(app.output.maker.way, ("PPM", "PNG"))
        print(f"The window toolkit is given the pictures as {app.output.maker.way}.")
        self.assertIn("Test critter", app.rig_words()[0])
        self.assertIn("ms", app.status_words()[0])
        self.assertEqual(app.settings.get("rig"), str(folder), "remembered for next time")
        panel = app.panel
        for name, button in panel.reaction_buttons.items():
            self.assertEqual(button.enabled, name in app.avatar.reactions, name)
            click(button)
        self.assertTrue(all(panel.reaction_buttons[n].enabled for n in ("blink", "wink", "happy", "curious")))
        pump(app, 0.1)
        click(panel.talk_button)
        self.assertTrue(app.pretend.talking)
        self.assertTrue(pump(app, 3, lambda: app.avatar.dials.value("voice") > 0.3), "it talks")
        click(panel.thinking)
        self.assertEqual(app.avatar.dials.value("thinking"), 1.0)
        click(panel.thinking)
        self.assertEqual(app.avatar.dials.value("thinking"), 0.0)
        slide(panel.liveliness, 1.5)
        pump(app, 0.2)
        self.assertEqual(app.settings.get("liveliness"), 1.5)
        self.assertEqual(app.avatar.dials.value("liveliness"), 1.5)
        click(panel.follow)
        self.assertFalse(app.settings.get("follow_mouse"))
        self.assertFalse(app.mouse.enabled)
        click(panel.backgrounds.buttons["#FF00FF"])
        self.assertEqual((app.settings.get("background"), app.output.background), ("#FF00FF", "#FF00FF"))
        with mock.patch.object(app_module.colorchooser, "askcolor", return_value=((0, 0, 255), "#0000ff")):
            app.pick_background()
        self.assertEqual(app.settings.get("background"), "#0000FF")
        self.assertEqual(panel.swatch.cget("bg"), "#0000FF")
        click(panel.rates.buttons[60])
        self.assertEqual(app.loop.fps, 60)
        click(panel.sizes.buttons[540])
        self.assertTrue(pump(app, 20, lambda: app.loading is None and app.avatar.size[1] == 540), "made again at 540")
        other = second_rig()
        with mock.patch.object(app_module.filedialog, "askdirectory", return_value=str(other)):
            app.choose_rig()
        self.assertTrue(pump(app, 20, lambda: app.loading is None and app.avatar.info.name == "Second critter"),
                        app.problem)
        app.output._closed()                            # its close box only hides it
        self.assertFalse(app.output.visible)
        self.assertFalse(app.settings.get("output_window"))
        self.assertFalse(panel.show_output.on)
        app.draw_hidden = False                         # as in everyday use: hidden means nothing is drawn
        self.assertIn("Every output is off", app.status_words()[0])
        if not REAL:                                    # (with a real screen this would show a window)
            click(panel.show_output)
            self.assertTrue(app.output.visible)
        app.close()
        saved = app_module.Settings(Places(self.home).settings)
        self.assertEqual((saved.get("rig"), saved.get("height"), saved.get("fps")), (str(other), 540, 60))
        self.assertEqual(self.errors, [])

    def test_the_microphone_moves_the_mouth_and_its_choices_are_remembered(self):
        loud = fakesound.Microphone("Pretend USB microphone", loudness=0.05)
        quiet = fakesound.Microphone("Pretend webcam microphone", loudness=0.0)
        mic = Microphone(loader=fakesound.loader(fakesound.SoundCard(loud, quiet)), retry=0.2)
        app = self.make(microphone=mic)
        app.start(rig=str(critter.rig()))
        self.assertTrue(pump(app, 20, lambda: app.avatar is not None and app.drawn >= 3), app.problem)
        panel = app.panel
        self.assertFalse(mic.enabled, "off until you switch it on")
        self.assertIn("Off", panel.mic_words.cget("text"))
        self.assertEqual(panel.mic_name.cget("text"), "Windows' default microphone")
        click(panel.listen)
        self.assertTrue(mic.enabled and app.settings.get("mic_on"))
        heard = pump(app, 6, lambda: app.avatar.dials.value("voice") > 0.5)
        listener = mic.listener
        self.assertTrue(heard, "your voice opens the mouth. What it saw: " + "; ".join([
            f"microphone says {mic.words()[0]!r}", f"level {mic.level:.2f}", f"enabled {mic.enabled}",
            f"pieces heard {listener.pieces if listener else None}",
            f"listener alive {listener.alive if listener else None}",
            f"pretend mic opened {loud.opened} times, asked channels {loud.asked_channels}",
            f"voice writers {app.avatar.dials.writers('voice')}", f"pictures drawn {app.drawn}",
            f"status {app.status_words()[0]!r}", "log: " + " | ".join(list(app.log.recent)[-6:]),
            "where the listening thread is now:\n" + where_is(listener.thread if listener else None)]))
        self.assertEqual(app.avatar.dials.value("speaking"), 1.0)
        self.assertGreater(panel.meter.coords(panel.meter_bar)[2], 80, "the meter shows it")
        pump(app, 1.1)
        self.assertIn("Pretend USB microphone", panel.mic_words.cget("text"))
        click(panel.next_mic)                 # the first one by name
        self.assertEqual(app.settings.get("mic_name"), "Pretend USB microphone")
        app.next_mic()
        self.assertEqual(app.settings.get("mic_name"), "Pretend webcam microphone")
        self.assertTrue(pump(app, 3, lambda: app.avatar.dials.value("voice") == 0.0), "the quiet one is heard now")
        app.next_mic()
        self.assertEqual(app.settings.get("mic_name"), "", "and round again to Windows' default")
        slide(panel.boost, -6)
        pump(app, 0.1)
        self.assertEqual((app.settings.get("mic_boost"), mic.boost), (-6.0, -6.0))
        self.assertTrue(mic.vowels and app.settings.get("mic_vowels"), "vowel shapes are on to begin with")
        click(panel.vowels)
        self.assertFalse(mic.vowels or app.settings.get("mic_vowels"), "and can be switched off")
        listener = mic.listener
        app.close()
        self.assertFalse(listener.alive, "closing stops listening")
        saved = app_module.Settings(Places(self.home).settings)
        self.assertEqual((saved.get("mic_on"), saved.get("mic_boost"), saved.get("mic_vowels")), (True, -6.0, False))
        self.assertEqual(self.errors, [])

    def test_without_the_soundcard_package_the_microphone_says_how_to_add_it(self):
        app = self.make(microphone=Microphone(loader=fakesound.missing(), python="C:\\Python\\python.exe"))
        app.start()
        click(app.panel.listen)
        self.assertFalse(app.panel.listen.on, "it stays off")
        self.assertFalse(app.settings.get("mic_on"))
        self.assertIn("pip install soundcard", app.panel.mic_words.cget("text"))
        app.close()
        self.assertEqual(self.errors, [])

    def test_the_see_through_window_and_spout2_get_the_pictures(self):
        maker, card = fakeoutputs.Maker(), fakeoutputs.PretendSpout()
        see = SeeThroughWindow(make=maker, windows=True)
        spout = Spout2(loader=card.loader, make_gl=card.make_gl, installed=True, windows=True)
        app = self.make(seethrough=see, spout=spout)
        app.start(rig=str(critter.rig()))
        self.assertTrue(pump(app, 20, lambda: app.avatar is not None and app.drawn >= 3), app.problem)
        panel = app.panel
        self.assertFalse(see.visible or spout.visible, "both off until you switch them on")
        click(panel.show_seethrough)
        click(panel.show_spout)
        self.assertTrue(app.settings.get("seethrough_on") and app.settings.get("spout_on"))
        self.assertTrue(pump(app, 5, lambda: maker.made and len(maker.made[0].frames) >= 3
                             and card.senders and len(card.senders[0].sent) >= 3), "both get pictures")
        window = maker.made[0]
        w, h = app.avatar.size
        self.assertEqual(window.frames[-1].shape, (h, w, 4))
        self.assertEqual(card.senders[0].sent[-1][1:3], (w, h))
        self.assertTrue(window.shown)
        app.set_output_window(False)
        app.draw_hidden = False                     # as in everyday use
        drawn = app.drawn
        self.assertTrue(pump(app, 3, lambda: app.drawn >= drawn + 3), "still drawn: the other outputs want it")
        self.assertNotIn("Every output is off", app.status_words()[0])
        face = app._face_on_screen()
        point = app.avatar.face_point()
        at = window.place()
        self.assertEqual(face, (at[0] + point[0], at[1] + point[1]), "the mouse is followed from this window")
        window.dragged_to(420, 240)
        self.assertEqual(app.settings.get("seethrough_place"), [420, 240])
        click(panel.seethrough_top)
        self.assertFalse(window.topmost)
        click(panel.spout_straight)
        self.assertTrue(spout.straight)
        pump(app, 1.1)
        self.assertIn("Sending", panel.spout_words.cget("text"))
        window.alt_f4()
        self.assertFalse(app.settings.get("seethrough_on"))
        self.assertFalse(panel.show_seethrough.on)
        click(panel.show_spout)
        self.assertFalse(spout.visible)
        drawn = app.drawn
        pump(app, 0.5)
        self.assertEqual(app.drawn, drawn, "every output off: nothing is drawn")
        self.assertIn("Every output is off", app.status_words()[0])
        app.close()
        self.assertTrue(window.destroyed)
        self.assertTrue(card.senders[0].released)
        saved = app_module.Settings(Places(self.home).settings)
        self.assertEqual((saved.get("seethrough_place"), saved.get("seethrough_top"), saved.get("spout_straight")),
                         ([420, 240], False, True))
        self.assertEqual(self.errors, [])

    def test_without_spoutgl_spout2_says_how_to_add_it(self):
        app = self.make(spout=Spout2(installed=False, windows=True, python="C:\\Python\\python.exe"))
        app.start()
        click(app.panel.show_spout)
        self.assertFalse(app.panel.show_spout.on)
        self.assertFalse(app.settings.get("spout_on"))
        self.assertIn("pip install SpoutGL", app.panel.spout_words.cget("text"))
        app.close()
        self.assertEqual(self.errors, [])

    def test_moods_hotkeys_and_other_programs(self):
        windows = fakeoutputs.PretendKeys()
        keys = Hotkeys(make=windows, windows=True)
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        app = self.make(hotkeys=keys)
        app.start(rig=str(critter.rig()))
        self.assertTrue(pump(app, 20, lambda: app.avatar is not None and app.drawn >= 3), app.problem)
        panel, dials = app.panel, app.avatar.dials

        # a mood, from the control window
        click(panel.moods.buttons["shy"])
        self.assertTrue(pump(app, 3, lambda: dials.value("look_y") > 0.4), "shy: she looks down")
        click(panel.moods.buttons[None])
        self.assertTrue(pump(app, 3, lambda: dials.writers("look_y") == []), "no mood: let go")

        # hotkeys
        self.assertFalse(windows.registered, "off until switched on")
        click(panel.hotkeys_on)
        self.assertTrue(app.settings.get("hotkeys_on"))
        self.assertEqual(len(windows.registered), len(hk.DEFAULTS))
        windows.press(hk.MOD_CONTROL | hk.MOD_SHIFT, 0x32)                  # Ctrl+Shift+2: cheerful
        self.assertEqual(app.moods.current.name, "cheerful")
        self.assertTrue(panel.moods.buttons["cheerful"].chosen)
        windows.press(hk.MOD_CONTROL | hk.MOD_ALT, ord("K"))                # Ctrl+Alt+K: thinking
        self.assertTrue(app.thinking and panel.thinking.on)
        windows.press(hk.MOD_CONTROL | hk.MOD_ALT, ord("T"))                # Ctrl+Alt+T: test talking
        self.assertTrue(app.pretend.talking)
        panel.open_hotkeys()
        editor = panel.editor
        editor.entries["react:blink"].delete(0, "end")
        editor.entries["react:blink"].insert(0, "alt+ctrl+b")
        editor.entries["react:wink"].delete(0, "end")
        editor.entries["react:wink"].insert(0, "Ctrl+Alt+Nope")
        click(editor.save_button)
        self.assertEqual(app.settings.get("hotkeys"), {"react:blink": "Ctrl+Alt+B"}, "only what differs is kept")
        self.assertEqual(editor.entries["react:blink"].get(), "Ctrl+Alt+B")
        self.assertIn("not a key", editor.notes["react:wink"].cget("text"))
        self.assertEqual(editor.entries["react:wink"].get(), "Ctrl+Alt+2", "it keeps its old key")
        editor.close()

        # another program
        panel.port.delete(0, "end")
        panel.port.insert(0, str(port))
        panel._new_port()
        click(panel.remote_on)
        self.assertTrue(app.remote.enabled and app.settings.get("remote_on"))
        self.assertEqual(app.settings.get("remote_port"), port)

        def ask(command):
            box = []
            t = threading.Thread(target=lambda: box.append(kalibur_remote.send(command, port)), daemon=True)
            t.start()
            self.assertTrue(pump(app, 5, lambda: bool(box)), f"no answer to {command}")
            return box[0]

        status = ask({"do": "status"})
        self.assertTrue(status["ok"])
        self.assertEqual(status["rig"], "Test critter")
        self.assertIn("happy", status["reactions"])
        self.assertIn("look_x", status["dials"])
        self.assertTrue(ask({"do": "react", "name": "happy"})["ok"])
        self.assertEqual(ask({"do": "mood", "name": "sleepy"}), {"ok": True, "mood": "sleepy"})
        self.assertTrue(panel.moods.buttons["sleepy"].chosen)
        self.assertTrue(ask({"do": "voice", "level": 0.9})["ok"])
        self.assertEqual((dials.value("voice"), dials.value("speaking")), (0.9, 1.0))
        self.assertTrue(ask({"do": "voice", "level": 0.9, "vowel": "U"})["ok"])
        self.assertEqual((dials.value("vowel_open"), dials.value("vowel_wide")), (0.15, -1.0), "saying u")
        self.assertIn("is one of a, e, i, o, u", ask({"do": "voice", "level": 0.5, "vowel": "y"})["error"])
        self.assertTrue(pump(app, 2, lambda: dials.value("voice") == 0.0), "it runs out by itself")
        self.assertEqual(ask({"do": "dial", "name": "thinking", "value": 0, "hold": 5})["value"], 0.0,
                         "another program counts more than the control window")
        bad = ask({"do": "dial", "name": "wings", "value": 1})
        self.assertFalse(bad["ok"])
        self.assertIn("There is no dial called \"wings\"", bad["error"])
        self.assertIn("not a command", ask({"do": "dance"})["error"])
        self.assertIn("from 0 to 1", ask({"do": "voice", "level": 2})["error"])
        pump(app, 1.1)
        self.assertIn("commands so far", panel.remote_words.cget("text"))

        app.close()
        self.assertTrue(windows.destroyed)
        self.assertFalse(app.remote.enabled)
        saved = app_module.Settings(Places(self.home).settings)
        self.assertEqual((saved.get("hotkeys_on"), saved.get("remote_on"), saved.get("remote_port")),
                         (True, True, port))
        self.assertEqual(self.errors, [])

    def test_the_default_character_is_opened_when_no_rig_is_chosen_yet(self):
        import shutil
        app = self.make()
        self.assertEqual(app.default_rig(), "", "none comes with the checks' own folder")
        app.places.default = Path(tempfile.mkdtemp()) / "default"
        shutil.copytree(critter.rig(), app.places.default / "Test critter")
        self.assertEqual(app.default_rig(), str(app.places.default / "Test critter"))
        app.start()
        self.assertTrue(pump(app, 20, lambda: app.avatar is not None and app.drawn >= 2), app.problem)
        self.assertEqual(app.avatar.info.name, "Test critter")
        app.close()

    def test_a_rig_reacts_and_its_moods_play(self):
        app = self.make()
        app.start(rig=str(critter.rig()))
        self.assertTrue(pump(app, 20, lambda: app.avatar is not None and app.drawn >= 3), app.problem)
        self.assertEqual(app.avatar.info.format, "Rig2D")
        self.assertIn("parts", app.rig_words()[0])
        self.assertTrue(app.panel.reaction_buttons["blink"].enabled)
        self.assertTrue(app.panel.reaction_buttons["happy"].enabled, "its drives use Happy")
        click(app.panel.reaction_buttons["happy"])
        engine = app.avatar.puppet
        collar = engine.slices["body"].start                   # a place near the top of her body
        before = float(engine.places[collar, 1])
        self.assertTrue(pump(app, 1, lambda: engine.places[collar, 1] < before - 1.0), "Happy: her shoulders lift")
        app.set_mood("excited")
        pump(app, 1.0)
        self.assertEqual(self.errors, [])
        self.assertFalse(app.stopped)
        app.close()

    def test_started_by_another_program_spout2_and_other_programs_come_on(self):
        app = self.make()
        app.start(connect=True)
        self.assertTrue(app.settings.get("spout_on") and app.settings.get("remote_on"),
                        "PostHawk starts it with --connect: it sends its pictures and listens for the mouth")

    def test_closing_gives_the_fonts_back_on_the_window_thread(self):
        """Left to the garbage collector, a font's clean-up can run on the microphone's thread and hang it
        (seen on a real PC: the listening thread waited forever inside a leftover font's clean-up)."""
        app = self.make()
        app.start()
        fonts = [app.theme.font, app.theme.bold, app.theme.big, app.theme.small]
        self.assertTrue(all(f.delete_font for f in fonts))
        app.close()
        self.assertFalse(any(f.delete_font for f in fonts), "nothing left for the garbage collector to do")
        self.assertEqual(self.errors, [])

    def test_a_broken_rig_says_why_and_the_one_showing_stays(self):
        app = self.make()
        app.start()
        self.opened(app, critter.rig())
        good = app.avatar
        app.open_rig(tempfile.mkdtemp())
        self.assertTrue(pump(app, 10, lambda: app.loading is None))
        self.assertIs(app.avatar, good)
        words, colour = app.rig_note()
        self.assertIn("no rig.json", words)
        self.assertIn("stays on", words)
        self.assertEqual(colour, "bad")
        self.assertIn("could not be opened", "\n".join(app.log.recent))

    def test_repeated_drawing_problems_stop_the_drawing_until_it_is_opened_again(self):
        app = self.make()
        app.start()
        self.opened(app, critter.rig())
        with mock.patch.object(app.avatar, "render", side_effect=RuntimeError("pretend problem")):
            self.assertTrue(pump(app, 5, lambda: app.stopped))
        self.assertIn("Drawing stopped", app.status_words()[0])
        self.assertIn("pretend problem", "\n".join(app.log.recent))
        app.reload_rig()
        self.assertTrue(pump(app, 20, lambda: app.loading is None and not app.stopped and app.drawn > 0))

    def test_a_problem_behind_a_button_is_logged_and_shown(self):
        app = app_module.App(Places(self.home), hidden=True, draw_hidden=True)     # its own reporting, not the test's
        self.addCleanup(app.close)
        app.start()
        button = app.panel.talk_button
        button.command = lambda: 1 / 0
        button.set_enabled(True)
        click(button)
        pump(app, 0.1)
        self.assertIn("ZeroDivisionError", app.status_words()[0])
        self.assertIn("Something went wrong in the window", "\n".join(app.log.recent))

    def test_the_check_run(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main_module.run(["--check", "--home", str(self.home), "--rig", str(critter.rig())])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("drew", out.getvalue())
        self.assertFalse(Places(self.home).settings.exists(), "a check run saves nothing")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main_module.run(["--check", "--home", str(self.home)]), 0)
        self.assertIn("no rig was chosen", out.getvalue())
        out = io.StringIO()
        with redirect_stdout(out):
            code = main_module.run(["--check", "--home", str(self.home), "--rig", tempfile.mkdtemp()])
        self.assertEqual(code, 1)
        self.assertIn("could not be opened", out.getvalue())


class Screen(unittest.TestCase):
    def test_windows_go_back_where_they_were_but_never_off_the_screens(self):
        area = (-1920, 0, 3840, 1080)                       # two screens, one left of the main one
        self.assertEqual(screen.keep_on_screen(-1500, 100, 400, 300, area), (-1500, 100))
        self.assertEqual(screen.keep_on_screen(-6000, 100, 400, 300, area), (-1920 - 400 + 60, 100))
        self.assertEqual(screen.keep_on_screen(5000, -50, 400, 300, area), (-1920 + 3840 - 60, 0))
        self.assertEqual(screen.keep_on_screen(5000, 9000, 400, 300, None), (5000, 9000), "unknown screens: as it was")

    def test_the_windows_niceties_do_nothing_elsewhere(self):
        if sys.platform == "win32":
            self.skipTest("this is about other systems")
        self.assertFalse(screen.sharp_on_windows())
        self.assertFalse(screen.own_taskbar_button())
        self.assertFalse(screen.fine_timer(True))
        self.assertIsNone(screen.desktop_area())


if __name__ == "__main__":
    unittest.main()
