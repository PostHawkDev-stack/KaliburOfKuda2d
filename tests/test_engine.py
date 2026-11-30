# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The engine (kalibur2d/engine.py, draw.py, avatar.py) on the made-up test critter. Needs numpy and OpenCV."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

if support.DRAWS:
    import numpy as np
    from kalibur2d import Avatar
    from kalibur2d.errors import RigError
    from kalibur2d.imaging import imread
    from support import critter


def over_white(frame):
    return frame[..., :3].astype(np.float32) + 255.0 * (1 - frame[..., 3:4] / 255.0)


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Critter(unittest.TestCase):
    def setUp(self):
        self.avatar = Avatar.open(critter.rig(), height=450, seed=4, card=False)
        self.engine = self.avatar.puppet
        self.addCleanup(self.avatar.close)

    def settle(self, seconds=1.2, life=0.0, **dials):
        d = self.avatar.dials
        d.write("liveliness", life, by="test", priority=99)
        for name, value in dials.items():
            d.write(name, value, by="test", priority=99)
        for _ in range(int(seconds * 30)):
            self.avatar.update(1 / 30)

    def hold(self, **values):
        self.engine.values.update(values)
        self.engine._pose(0.0)

    def test_at_rest_she_is_drawn_as_she_was_drawn(self):
        self.settle()
        self.hold(blink_left=0.0, blink_right=0.0)
        frame = self.avatar.render()
        w, h = self.avatar.size
        self.assertEqual(frame.shape, (h, w, 4))
        import cv2
        rest = imread(Path(critter.rig()) / "preview.png")
        rest = cv2.resize(rest, (w, h), interpolation=cv2.INTER_AREA)
        off = np.abs(over_white(frame) - over_white(rest)).max(axis=2)
        self.assertLess(float((off > 60).mean()), 0.02, "all but her edges match her drawing")
        self.assertEqual(int(frame[0, 0, 3]), 0, "see-through round her")
        self.assertIn("Rig2D", self.avatar.info.describe())
        self.assertIn("processor", self.engine.note)

    def test_a_blink_brings_the_lids_down_and_a_wink_shuts_one_eye(self):
        self.settle()
        eye = self.engine.eyes[0]
        lid, top, below = eye["lid"]
        self.hold(blink_left=0.0, blink_right=0.0)
        open_height = float(np.ptp(self.engine.places[lid, 1] - top))
        lash_rest = self.engine.places[eye["lash"][0], 1].copy()
        self.hold(blink_left=1.0, blink_right=1.0)
        shut_height = float((self.engine.places[lid, 1] - top).max())
        self.assertLess(open_height, 1e-6, "open: the lid lies flat under the lash")
        self.assertGreater(shut_height, 5.0, "shut: it reaches down over the eye")
        self.assertGreater(float((self.engine.places[eye["lash"][0], 1] - lash_rest).max()), 3.0, "and the lash rides it")
        self.hold(blink_left=1.0, blink_right=0.0)
        heights = [float((self.engine.places[e["lid"][0], 1] - e["lid"][1]).max()) for e in self.engine.eyes]
        sides = [e["side"] for e in self.engine.eyes]
        self.assertGreater(heights[sides.index("l")], 5.0)
        self.assertLess(heights[sides.index("r")], 1e-6)

    def test_her_eyes_look_and_her_head_follows_up_to_ten_degrees(self):
        self.settle()
        iris = self.engine.eyes[0]["iris"]
        nose = self.engine.slices["face"]
        rest_iris = self.engine.places[iris].mean(axis=0)
        rest_face = self.engine.places[nose].copy()
        self.settle(look_x=1.0)
        self.assertGreater(self.engine.places[iris].mean(axis=0)[0], rest_iris[0] + 2.0, "her eyes go right")
        self.assertAlmostEqual(self.engine.pose["yaw"], np.radians(10.0) * 0.7, delta=0.01, msg="her head follows")
        self.settle(look_x=1.0, turn_x=1.0)
        self.assertLessEqual(self.engine.pose["yaw"], np.radians(10.0) + 1e-6, "never past ten degrees")
        moved = self.engine.places[nose] - rest_face
        self.assertGreater(float(moved[:, 0].max()), 4.0, "the middle of her face slides round")
        self.settle(look_x=-1.0, turn_x=-1.0)
        self.assertLess(float((self.engine.places[nose] - rest_face)[:, 0].min()), -4.0, "and the other way")

    def test_she_talks_with_the_voice_and_reacts(self):
        d = self.avatar.dials
        d.write("voice", 0.9, by="test")
        d.write("speaking", 1.0, by="test")
        self.settle(0.5)
        closed = self.engine.mouth["closed"]
        self.assertLess(float(self.engine.alpha[closed].mean()), 0.2, "her closed mouth has given way")
        shown = sum(float(self.engine.alpha[sl].mean()) for sl, _ in self.engine.mouth["shapes"].values())
        self.assertAlmostEqual(shown, 1.0, delta=0.15, msg="to one open mouth")
        self.assertEqual(set(self.avatar.reactions), {"blink", "wink", "happy", "curious", "twitch", "flutter"})
        for reaction in self.avatar.reactions:
            self.avatar.trigger(reaction)
        self.settle(0.3)
        with self.assertRaises(ValueError):
            self.avatar.trigger("somersault")
        self.assertTrue(np.isfinite(self.engine.places).all())

    def test_what_hangs_trails_a_turn_and_settles_again(self):
        self.settle(2.0)
        hair = self.engine.sways[[s["name"] for s in self.engine.sways].index("hair")]
        tips = hair["index"][hair["h"] > 0.9]
        rest = self.engine.places[tips, 0].mean()
        self.avatar.dials.write("turn_x", 1.0, by="test", priority=99)
        furthest = 0.0
        for _ in range(20):
            self.avatar.update(1 / 30)
            furthest = max(furthest, abs(self.engine.places[tips, 0].mean() - rest))
        self.assertGreater(furthest, 1.0, "her hair's ends swing")
        self.settle(4.0)
        settled = self.engine.places[tips, 0].mean()
        self.settle(1.0)
        self.assertLess(abs(self.engine.places[tips, 0].mean() - settled), 0.3, "and come to rest")

    def test_the_graphics_card_and_the_processor_draw_the_same_picture(self):
        try:
            card = Avatar.open(critter.rig(), height=450, seed=4, card=True)
        except RigError as e:                               # no rig problem is expected here
            self.fail(str(e))
        self.addCleanup(card.close)
        if card.puppet.kind != "graphics card":
            self.skipTest("this computer has no graphics card the checks can draw on: " + str(card.puppet.note))
        for avatar in (self.avatar, card):
            avatar.dials.write("liveliness", 0.0, by="test", priority=99)
            avatar.dials.write("look_x", 0.6, by="test", priority=99)
            for _ in range(30):
                avatar.update(1 / 30)
            avatar.puppet.values.update(blink_left=0.4, blink_right=0.4, mouth=0.8, vowel_a=0.8)
            avatar.puppet._pose(0.0)
        a, b = over_white(self.avatar.render()), over_white(card.render())
        off = np.abs(a - b).max(axis=2)
        self.assertLess(float((off > 48).mean()), 0.02, "the two ways of drawing agree but for edge pixels")

    def test_a_rig_that_cannot_be_used_says_why(self):
        import shutil
        import tempfile
        folder = Path(tempfile.mkdtemp()) / "broken"
        shutil.copytree(critter.rig(), folder)
        (folder / "sheet.png").write_bytes(b"not a picture")
        with self.assertRaises(RigError) as caught:
            Avatar.open(folder, card=False)
        self.assertIn("not a picture", str(caught.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
