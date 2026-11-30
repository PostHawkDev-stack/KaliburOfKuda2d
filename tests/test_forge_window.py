# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""KaliburForge's window (kaliburforge_app/window.py): a character taken from a picture to the rigs folder with
its buttons, no model used. Needs numpy and OpenCV, and a window toolkit (the real one, or the stand-in)."""
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

tk, REAL = support.window_toolkit()
if support.DRAWS:
    from kalibur2d import rig as rigs
    from kalibur2d.imaging import imwrite
    from kalibur2d_app.paths import Places
    from kaliburforge_app import window as window_module
    from kaliburforge_app.window import ForgeWindow
    from support import critter


def click(widget):
    """Press a button as a mouse click would (see tests/test_windows.py for why the two toolkits differ)."""
    if REAL:
        assert widget.bind("<Button-1>"), "the button listens to the left mouse button"
        widget.after_idle(widget._click)
        widget.update()
    else:
        widget.event_generate("<Button-1>")


class Press:
    """A press of the mouse at a place on a picture."""

    def __init__(self, x, y, delta=0):
        self.x, self.y, self.delta = int(round(x)), int(round(y)), delta


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class MarkingView(unittest.TestCase):
    """The marking window's sums (no window needed): what is on show, zoomed and moved about."""

    def test_zooming_keeps_the_place_under_the_pointer_and_never_loses_the_picture(self):
        from kaliburforge_app.marker import MOST, View
        view = View((832, 1216), (640, 660))
        self.assertAlmostEqual(view.zoom, 660 / 1216)
        self.assertAlmostEqual(view.to_picture(320, 330)[0], 416, delta=1)     # the whole picture, in the middle
        before = view.to_picture(320, 300)
        for _ in range(4):
            view.zoom_by(1.5, 320, 300)
        after = view.to_picture(320, 300)
        self.assertLess(abs(after[0] - before[0]) + abs(after[1] - before[1]), 0.01)
        back = view.to_screen(*after)
        self.assertLess(abs(back[0] - 320) + abs(back[1] - 300), 0.01)
        view.move_by(-99999, -99999)                        # dragged far off: it stops at her drawing's edge
        self.assertAlmostEqual(view.to_picture(640, 660)[0], 832, delta=0.01)
        self.assertAlmostEqual(view.to_picture(640, 660)[1], 1216, delta=0.01)
        for _ in range(30):
            view.zoom_by(1.5)
        self.assertAlmostEqual(view.zoom, MOST)
        for _ in range(60):
            view.zoom_by(1 / 1.5)
        self.assertAlmostEqual(view.zoom, view.fit)

    def test_a_box_is_drawn_where_it_lies_in_her_drawing_at_any_zoom(self):
        import numpy as np
        from kaliburforge_app.marker import COLOURS, View
        picture = np.full((1216, 832, 3), 200, np.uint8)
        picture[600:610, 400:410] = (0, 0, 255)             # a small red square
        view = View((832, 1216), (640, 660))
        for times in (1, 3, 8):
            view.whole()
            view.zoom_by(times, *view.to_screen(405, 605))
            piece = view.piece(picture, {"mouth": (380, 580, 430, 630)})
            self.assertEqual(piece.shape, (660, 640, 3))
            x, y = [int(v) for v in view.to_screen(405, 605)]
            self.assertEqual(tuple(piece[y, x]), (0, 0, 255), "her drawing shows through, where it should be")
            x, y = [int(round(v)) for v in view.to_screen(380, 605)]
            self.assertEqual(tuple(piece[y, x]), COLOURS["mouth"], "the box's left edge")


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Window(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.places = Places(self.home)
        self.window = ForgeWindow(self.places, hidden=True)
        self.window.forge._cards = []                       # no card is asked after in the checks
        self.addCleanup(self.window.close)
        self.picture = self.home / "critter.png"
        imwrite(self.picture, critter.picture())
        self.chosen = [str(self.picture), str(self.picture)]
        self.started = []
        original = window_module.filedialog.askopenfilename
        window_module.filedialog.askopenfilename = lambda **kw: self.chosen.pop(0) if self.chosen else ""
        self.addCleanup(lambda: setattr(window_module.filedialog, "askopenfilename", original))
        self.window.launch = lambda cmd, **kw: self.started.append(cmd)
        self.opened = []
        self.window.open_file = self.opened.append

    def pump(self, until, seconds=60):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not until():
            self.window.root.update()
            time.sleep(0.01)
        self.assertTrue(until(), "the window did not get there in time:\n" + self.said())

    def said(self):
        return self.window.said.get("1.0", "end")

    def free(self):
        return self.window.busy is None

    def press_picture(self, place):
        """Press on the picture on show, at a place given in her drawing's own pixels."""
        w = self.window
        press = Press(place[0] * w._scale, place[1] * w._scale)
        if REAL:
            w._pressed_picture(press)
        else:
            w.view.event_generate("<Button-1>", x=press.x, y=press.y)

    def test_a_finished_picture_goes_through_both_gates_to_the_rigs_folder(self):
        w = self.window
        click(w.sheet_button)                               # nothing is open yet: nothing happens
        self.assertIsNone(w.job)
        w.open_job()
        self.assertIn("Give her a name first.", self.said())
        w.name.insert(0, "Window critter")
        w.open_job()
        self.assertIn("Started a new job for Window critter", self.said())
        self.assertFalse(w.approve_button.enabled)
        w.made_with.insert(0, "Grok by xAI")
        w.made_by.insert(0, "Someone")
        click(w.pick_button)
        self.assertIn("Took a copy of critter.png", self.said())
        self.assertTrue(self.picture.is_file(), "her own file is left where it was")
        click(w.finished)
        self.assertTrue(w.job.data["finished"])
        self.assertFalse(w.sheet_button.enabled, "a finished picture needs no job sheet")

        click(w.draw_button)
        self.pump(lambda: self.free() and w.job.stage == "drawn")
        self.assertIn("marked as already finished", self.said())
        self.assertFalse(w.back_button.enabled, "and cannot be sent back to be drawn again")
        self.assertFalse(w.rig_button.enabled, "no rig before gate 1 is passed")
        self.assertFalse(self.opened)
        click(w.full_button)                                # her drawing, full size, in the computer's own viewer
        self.assertEqual(self.opened, [Path(w.job.data["drawing"])])
        click(w.approve_button)
        self.assertEqual(w.job.stage, "approved")

        click(w.rig_button)
        self.assertEqual(w.busy, "Making her rig")
        self.assertFalse(w.rig_button.enabled, "one thing at a time")
        self.pump(lambda: self.free() and w.job.stage == "rigged")
        self.assertIn("Her rig is made (gate 2)", self.said())
        first = rigs.read(w.job.rig)
        click(w.try_button)
        self.assertEqual(self.started[0][1:4], ["-m", "kalibur2d_app", "--home"])
        self.assertEqual(self.started[0][-3:], ["--try", "--rig", str(w.job.rig)])

        # gate 2, sent back: her eyes and mouth pointed out by hand
        click(w.point_button)
        self.assertEqual(w._points, [])
        self.assertIn("the eye on the LEFT of the picture", w.caption.cget("text"))
        self.press_picture(critter.EYES[0])
        self.assertIn("the eye on the RIGHT of the picture", w.caption.cget("text"))
        self.press_picture(critter.EYES[1])
        self.press_picture(critter.MOUTH)
        self.pump(lambda: self.free() and w.job.stage == "rigged")
        self.assertIn("Your own marks were used for: her left eye, her right eye, her mouth.", self.said())
        marks = w.job.tweaks["marks"]
        self.assertTrue(marks["eye_l"][0] < critter.EYES[0][0] < marks["eye_l"][2])
        self.assertTrue(w.forget_button.enabled)
        # and sent back again: her hair swings less
        click(w.sway.buttons[0.5])
        self.pump(lambda: self.free() and w.job.stage == "rigged" and "swings 50% as far" in self.said())
        self.assertAlmostEqual(rigs.read(w.job.rig).sways[0]["reach"], 0.5 * first.sways[0]["reach"], places=3)
        click(w.forget_button)
        self.pump(lambda: self.free() and "marks" not in w.job.tweaks and w.job.stage == "rigged")
        # and once more: boxes drawn in the marking window, zoomed in
        click(w.mark_button)
        m = w.marker
        self.assertEqual(sorted(m.boxes), ["ear_l", "ear_r", "eye_l", "eye_r", "iris_l", "iris_r", "mouth"],
                         "it begins from what was found")
        self.assertTrue(m.boxes["eye_l"][0] < critter.EYES[0][0] < m.boxes["eye_l"][2])
        click(w.mark_button)
        self.assertIs(w.marker, m, "one marking window at a time")
        at = m.view.to_screen(*critter.MOUTH)
        m._wheel(Press(at[0], at[1], delta=120))
        m._wheel(Press(at[0], at[1], delta=120))
        self.assertAlmostEqual(m.view.zoom / m.view.fit, 2.25, places=2)
        near = m.view.to_screen(*critter.MOUTH)
        self.assertLess(abs(near[0] - at[0]) + abs(near[1] - at[1]), 2, "what is under the pointer stays there")
        m.choose("mouth")
        a, b = m.view.to_screen(critter.MOUTH[0] - 31, critter.MOUTH[1] - 14), m.view.to_screen(critter.MOUTH[0] + 31, critter.MOUTH[1] + 8)
        m._begin(Press(*a))
        m._drag(Press(*b))
        self.assertIsNotNone(m._live)
        m._end(Press(*b))
        m._begin(Press(*a))
        m._end(Press(*a))                                   # a press without a drag changes nothing
        box = [int(round(v)) for v in m.boxes["mouth"]]
        for got, meant in zip(box, (critter.MOUTH[0] - 31, critter.MOUTH[1] - 14, critter.MOUTH[0] + 31, critter.MOUTH[1] + 8)):
            self.assertLessEqual(abs(got - meant), 1)
        self.assertEqual(m.mine, {"mouth"}, "only what she drew is hers; the rest is left to the finder")
        m.choose("ear_l")
        m.clear()
        self.assertNotIn("ear_l", m.boxes)
        self.assertIn("Your boxes (thick): Mouth.", m.said.cget("text"))
        m.finish()
        self.assertTrue(m.closed)
        self.pump(lambda: self.free() and w.job.stage == "rigged" and w.job.tweaks.get("drawn"))
        self.assertEqual(w.job.tweaks["drawn"], ["mouth"])
        self.assertEqual(w.job.tweaks["marks"]["mouth"], box)
        self.assertIn("boxes were drawn by hand round her mouth)", " ".join(w.job.data["happened"]))
        click(w.mark_button)                                # opened again: her own box is still hers
        self.assertEqual(w.marker.mine, {"mouth"})
        self.assertEqual([int(v) for v in w.marker.boxes["mouth"]], box)
        w.marker.choose("eye_l")                            # one eye drawn: the finder's other eye makes the pair
        a, b = w.marker.view.to_screen(critter.EYES[0][0] - 36, critter.EYES[0][1] - 22), w.marker.view.to_screen(critter.EYES[0][0] + 36, critter.EYES[0][1] + 26)
        w.marker._begin(Press(*a))
        w.marker._end(Press(*b))
        sent = []
        w.marker.done = sent.append
        w.marker.finish()
        self.assertEqual(sorted(sent[0]), ["eye_l", "eye_r", "mouth"])
        import json
        self.assertEqual(json.loads((w.job.work / "marks.json").read_text(encoding="utf-8"))["mouth"], box)

        click(w.pack_button)
        self.assertEqual(w.job.stage, "packed")
        packed = self.places.rigs / "Window critter"
        self.assertIn("by its own ways, with no AI model.", (packed / "CREDITS.txt").read_text(encoding="utf-8"))
        self.assertIn("AI-generated character art.\nConcept art made with Grok by xAI.\nBrought to KaliburForge by Someone.",
                      (packed / "CREDITS.txt").read_text(encoding="utf-8"))
        self.assertEqual(rigs.read(packed).name, "Window critter")

        w.check()
        self.pump(lambda: self.free() and "not here yet" in self.said())
        self.assertIn("A finished drawing can still be made into a rig without any of them", self.said())
        self.assertIn("Gate 2: approved.", " ".join(w.job.data["happened"]))

    def test_pointing_can_be_left_off_and_a_job_is_found_again(self):
        w = self.window
        w.name.insert(0, "Second")
        w.open_job()
        w.description.insert("1.0", "long brown hair, green eyes")
        click(w.pick_button)
        click(w.finished)
        click(w.draw_button)
        self.pump(lambda: self.free() and w.job.stage == "drawn")
        click(w.approve_button)
        click(w.point_button)
        self.press_picture(critter.EYES[0])
        click(w.point_button)                               # pressed again: never mind
        self.assertIsNone(w._points)
        self.assertIn("nothing was changed", self.said())
        self.assertNotIn("marks", w.job.tweaks)
        self.press_picture(critter.EYES[1])                 # a press when not pointing does nothing
        self.assertTrue(self.free())
        w.close()
        again = ForgeWindow(self.places, hidden=True)
        self.addCleanup(again.close)
        again.forge._cards = []
        again.name.insert(0, "Second")
        again.open_job()
        self.assertEqual(again.job.stage, "approved")
        self.assertEqual(again.description.get("1.0", "end").strip(), "long brown hair, green eyes")
        self.assertTrue(again.finished.on)
        self.assertIn("Gate 1 is passed", again.stage.cget("text"))

    def test_words_for_the_drawing_model_changed_by_hand_keep_the_rules(self):
        w = self.window
        w.name.insert(0, "Third")
        w.open_job()
        w.description.insert("1.0", "long brown hair, green eyes, blue shirt")
        w.forge.settings.set("use_secretary", False)
        click(w.sheet_button)
        self.pump(lambda: self.free() and w.job.stage == "sheet")
        self.assertIn("written plainly, without the secretary", self.said())
        self.assertIn("long brown hair", w.prompt.get("1.0", "end"))
        w.prompt.insert("end", ", red scarf, toddler")
        click(w.keep_button)
        self.assertIn("red scarf", w.job.data["prompt"]["draw"])
        self.assertNotIn("toddler", w.job.data["prompt"]["draw"])
        self.assertIn("Left out: toddler. KaliburForge does not make characters who are minors.", self.said())
        click(w.draw_button)                                # no drawing model here: said in plain words
        self.pump(lambda: self.free() and "The drawing model is not set up" in self.said())
        self.assertEqual(w.job.stage, "sheet")


if __name__ == "__main__":
    unittest.main(verbosity=2)
