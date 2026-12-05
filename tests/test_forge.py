# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""KaliburForge's own ways, with no model (kaliburforge/cutout.py, features.py, layers.py, mouths.py, rigger.py,
packer.py, pipeline.py), on the made-up test critter. Needs numpy and OpenCV."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

if support.DRAWS:
    import cv2
    import numpy as np
    from kalibur2d import rig as rigs
    from kalibur2d.errors import RigError
    from kalibur2d.imaging import imread
    from kaliburforge import cutout, features, layers, mouths, packer, pipeline, rigger
    from kaliburforge.errors import ForgeError
    from kaliburforge.forge import boxes_from, marks_from
    from support import critter


def inside(point, box, slack=0):
    return box[0] - slack <= point[0] <= box[2] + slack and box[1] - slack <= point[1] <= box[3] + slack


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Steps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drawing = critter.picture()
        cls.back = cutout.background_colour(cls.drawing)
        cls.figure, cls.note = cutout.cut(cls.drawing)
        cls.marks, cls.extra = features.find(cls.figure)
        cls.parts = layers.split(cls.figure, cls.marks, cls.extra, back=cls.back)

    def test_she_is_cut_out_of_her_background(self):
        self.assertIsNone(self.note)
        self.assertTrue(np.allclose(self.back, critter.BACK, atol=2))
        solid = self.figure[..., 3] > 128
        self.assertFalse(solid[5, 5] or solid[5, -5], "the background is see-through")
        self.assertTrue(solid[340, 320] and solid[800, 320], "her face and her shirt are not")
        self.assertFalse(solid[640, 320 - 200], "nor is the air beside her")
        x0, y0, x1, y1 = cutout.box_of(self.figure[..., 3])
        self.assertTrue(140 <= x0 <= 155 and 60 <= y0 <= 72 and 488 <= x1 <= 500 and y1 == 900)

    def test_a_drawing_that_cannot_be_cut_out_says_why(self):
        noise = np.random.default_rng(3).integers(0, 255, (500, 400, 3), dtype=np.uint8)
        with self.assertRaises(RigError) as caught:
            cutout.cut(noise)
        self.assertIn("no plain background", str(caught.exception))
        with self.assertRaises(RigError) as caught:
            cutout.cut(np.full((500, 400, 3), 250, np.uint8))
        self.assertIn("nearly all background", str(caught.exception))
        clear = np.zeros((500, 400, 4), np.uint8)
        clear[100:400, 100:300] = (90, 120, 200, 255)
        figure, note = cutout.cut(clear)                    # already see-through round her: used as it is
        self.assertIn("already had a see-through background", note)
        self.assertTrue(np.array_equal(figure, clear))

    def test_her_eyes_mouth_face_and_ears_are_found_where_they_were_drawn(self):
        m = self.marks
        for side, centre in zip("lr", critter.EYES):
            eye = m.eyes[side]
            self.assertTrue(inside(centre, eye["box"]), f"eye {side}")
            self.assertTrue(inside((centre[0], centre[1] + 4), eye["iris"]), "its iris is inside it")
            self.assertLess(eye["iris"][2] - eye["iris"][0], 0.75 * (eye["box"][2] - eye["box"][0]))
            span = eye["span"][1] - eye["span"][0]
            self.assertEqual((len(eye["top"]), len(eye["bottom"])), (span, span))
            self.assertTrue(all(b >= t for t, b in zip(eye["top"], eye["bottom"])), "its opening never crosses itself")
        self.assertTrue(inside(critter.MOUTH, m.mouth, slack=8))
        self.assertAlmostEqual(m.face["apart"], 100.0, delta=4)
        self.assertAlmostEqual(m.face["axis"], 320.0, delta=3)
        self.assertAlmostEqual(m.face["chin"][1], 468.0, delta=6)
        self.assertTrue(np.allclose(m.face["skin"], critter.SKIN, atol=6))
        self.assertGreater(m.collar[1], m.face["chin"][1])
        self.assertEqual(len(m.ears), 2)
        self.assertLess(m.ears[0][2], m.ears[1][0] + 40, "left ear, then right")
        self.assertLess(m.ears[0][1], 80, "they rise above her head")
        json.dumps(m.as_json())                         # plain numbers only

    def test_a_drawing_with_no_face_says_so_in_plain_words(self):
        blank = np.full((600, 500, 3), 240, np.uint8)
        cv2.circle(blank, (250, 300), 150, (120, 160, 200), -1)
        figure, _ = cutout.cut(blank)
        with self.assertRaises(RigError) as caught:
            features.find(figure)
        self.assertIn("eyes could not be found", str(caught.exception))

    def test_her_parts_lie_back_together_as_her_drawing(self):
        names = set(self.parts)
        self.assertLessEqual({"body", "face", "hair", "mouth", "ear_l", "ear_r", "white_l", "white_r", "iris_l", "iris_r",
                              "lid_l", "lid_r", "lash_l", "lash_r"}, names)
        order = rigger.drawing_order(self.parts)
        self.assertLess(order.index("body"), order.index("face"))
        self.assertLess(order.index("white_l"), order.index("iris_l"))
        self.assertLess(order.index("iris_l"), order.index("face"))
        self.assertLess(order.index("face"), order.index("lash_l"))
        self.assertEqual(order[-1], "hair")
        at_rest = [n for n in order if not n.startswith("lid_")]
        together = layers.together(self.parts, critter.SIZE, at_rest)
        a = together[..., 3:4].astype(np.float32) / 255.0
        flat = together[..., :3] * a + np.array(self.back) * (1 - a)
        off = np.abs(flat - self.drawing.astype(np.float32)).max(axis=2)
        self.assertLess(float((off > 40).mean()), 0.01, "but for a few edge pixels")

    def test_what_a_part_hides_is_painted_in_underneath(self):
        face, (fx, fy) = self.parts["face"]
        body, (bx, by) = self.parts["body"]
        hair, (hx, hy) = self.parts["hair"]

        def alpha(part, at, x, y):
            px, py = x - at[0], y - at[1]
            return int(part[py, px, 3]) if 0 <= py < part.shape[0] and 0 <= px < part.shape[1] else 0

        self.assertGreater(alpha(hair, (hx, hy), 320, 230), 200, "her fringe is hair")
        self.assertGreater(alpha(face, (fx, fy), 320, 290), 200, "and there is forehead under it")
        skin = face[290 - fy, 320 - fx, :3].astype(float)
        self.assertTrue(np.allclose(skin, critter.SKIN, atol=30), "painted her skin's colour")
        for cx, cy in critter.EYES:
            self.assertLess(alpha(face, (fx, fy), cx, cy + 6), 60, "her face has a hole where each eye opens")
        self.assertGreater(alpha(body, (bx, by), 205, 620), 200, "her shoulder runs on under her hair")
        white, (wx, wy) = self.parts["white_l"]
        cx, cy = critter.EYES[0]
        under_iris = white[cy + 4 - wy, cx - wx]
        self.assertGreater(int(under_iris[3]), 200)
        self.assertGreater(int(under_iris[:3].min()), 180, "the white is white where her iris was")

    def test_five_open_mouths_are_drawn_in_her_colours(self):
        opens = mouths.open_mouths(self.figure, self.marks.mouth, self.marks.face["skin"], 1.5)
        self.assertEqual(set(opens), {"mouth_a", "mouth_i", "mouth_u", "mouth_e", "mouth_o"})
        sizes = {k: v[0].shape[:2] for k, v in opens.items()}
        self.assertGreater(sizes["mouth_a"][0], sizes["mouth_i"][0], "A opens taller than I")
        self.assertGreater(sizes["mouth_i"][1], sizes["mouth_u"][1], "I is wider than U")
        line = (self.marks.mouth[1] + self.marks.mouth[3]) / 2
        for name, (picture, (x, y)) in opens.items():
            self.assertEqual(picture.shape[2], 4)
            self.assertGreater(int(picture[..., 3].max()), 250, name)
            self.assertEqual(int(picture[0, 0, 3]), 0, "see-through round it")
            self.assertLess(abs(y - line), 12, f"{name} opens from her lip line down")
            centre = x + picture.shape[1] / 2
            self.assertLess(abs(centre - (self.marks.mouth[0] + self.marks.mouth[2]) / 2), 4, "and is centred on it")
            dark = picture[picture[..., 3] > 250][:, :3].min(axis=1)
            self.assertLess(int(dark.min()), 110, "its inside is dark")

    def test_the_sheet_holds_every_part_with_room_between(self):
        sheet, boxes = packer.pack(self.parts)
        self.assertEqual(set(boxes), set(self.parts))
        taken = np.zeros(sheet.shape[:2], np.uint8)
        for name, (x, y, w, h) in boxes.items():
            picture = self.parts[name][0]
            self.assertEqual((h, w), picture.shape[:2])
            self.assertTrue(np.array_equal(sheet[y:y + h, x:x + w], picture), name)
            taken[max(y - 4, 0):y + h + 4, max(x - 4, 0):x + w + 4] += 1
        self.assertEqual(int(taken.max()), 1, "no two parts within a few pixels of each other")

    def test_marks_by_hand_are_boxes_round_what_was_pointed_at(self):
        marks = marks_from([critter.EYES[1], critter.EYES[0], critter.MOUTH])        # eyes in either order
        self.assertTrue(inside(critter.EYES[0], marks["eye_l"]) and inside(critter.EYES[1], marks["eye_r"]))
        self.assertTrue(inside(critter.MOUTH, marks["mouth"]))
        found, _ = features.find(self.figure, marks)
        self.assertEqual(found.eyes["l"]["box"], self.marks.eyes["l"]["box"], "pointing at what is there changes nothing")
        with self.assertRaises(ForgeError) as caught:
            marks_from([(100, 100), (102, 100), (101, 150)])
        self.assertIn("too close", str(caught.exception))
        with self.assertRaises(ForgeError) as caught:
            marks_from([(100, 100), (200, 100), (150, 60)])
        self.assertIn("below her eyes", str(caught.exception))
        with self.assertRaises(ForgeError):
            marks_from([(1, 2)])

    def test_boxes_drawn_by_hand_are_tidied_and_used_as_drawn(self):
        (lx, ly), (rx, ry), (mx, my) = critter.EYES[0], critter.EYES[1], critter.MOUTH
        drawn = {"eye_l": (rx + 34, ry + 24, rx - 34, ry - 24),            # dragged backwards, and on the wrong side
                 "eye_r": (lx - 34, ly - 24, lx + 34, ly + 24), "mouth": (mx - 30.4, my - 12, mx + 30, my + 9)}
        boxes = boxes_from(drawn)
        self.assertEqual(boxes["eye_l"], [lx - 34, ly - 24, lx + 34, ly + 24], "left is the picture's left")
        self.assertEqual(boxes["mouth"], [mx - 30, my - 12, mx + 30, my + 9])
        found, extra_drawn = features.find(self.figure, boxes, sure=tuple(boxes))
        self.assertEqual(found.mouth, boxes["mouth"], "her mouth is the box that was drawn")
        self.assertEqual(extra_drawn["hair_seed"], self.extra["hair_seed"], "and where her hair is looked for is as it was")
        nowhere = dict(boxes, mouth=[mx - 30, my + 40, mx + 30, my + 52])        # a mouth pointed out where no line is
        placed, extra_placed = features.find(self.figure, nowhere)
        self.assertIn("No mouth line was seen", " ".join(placed.notes))
        self.assertEqual(extra_placed["hair_seed"], self.extra["hair_seed"])
        for side, name in (("l", "eye_l"), ("r", "eye_r")):
            eye, was = found.eyes[side], self.marks.eyes[side]
            self.assertEqual(eye["span"], [boxes[name][0], boxes[name][2]], "her eye is as wide as the box drawn")
            self.assertEqual((len(eye["top"]), len(eye["bottom"])), (eye["span"][1] - eye["span"][0],) * 2)
            self.assertLessEqual(abs(max(eye["bottom"]) - (boxes[name][3] - 1)), 1, "and as low as its bottom")
            middle = (was["span"][0] + was["span"][1]) // 2
            self.assertAlmostEqual(eye["top"][middle - eye["span"][0]], was["top"][middle - was["span"][0]], delta=0.5,
                                   msg="its top is still the underside of her lash, as read")
            opening = extra_drawn["eyes"][side]["opening"]
            self.assertFalse(opening[:, :boxes[name][0]].any() or opening[:, boxes[name][2]:].any())
        small = dict(boxes, eye_l=[lx - 20, ly - 12, lx + 20, ly + 16])           # her iris boxed as her eye
        kept, _ = features.find(self.figure, small, sure=("eye_l", "eye_r"))
        for got, was in zip(kept.eyes["l"]["span"], self.marks.eyes["l"]["span"]):
            self.assertLessEqual(abs(got - was), 2, "her eye is still the eye that was read, not the small box")
        self.assertIn("smaller than the eye that was read", " ".join(kept.notes))
        looked, _ = features.find(self.figure, boxes)
        self.assertEqual(looked.mouth, self.marks.mouth, "a box that is only a hint is only looked near")
        self.assertEqual(looked.eyes["l"]["span"], self.marks.eyes["l"]["span"])
        was = self.marks.eyes["l"]["iris"]
        iris = boxes_from({"iris_l": [was[0] + 3, was[1] + 2, was[2] - 5, was[3] - 2]})         # one iris alone
        found, extra = features.find(self.figure, iris, sure=tuple(iris))
        for got, meant in zip(found.eyes["l"]["iris"], iris["iris_l"]):
            self.assertLessEqual(abs(got - meant), 1, "her iris is the round in the box that was drawn")
        self.assertEqual(found.eyes["r"]["iris"], self.marks.eyes["r"]["iris"], "her other iris is as it was found")
        self.assertFalse(extra["eyes"]["l"]["iris"][was[1] + 2, was[0] + 3], "a round, not the box's corners")
        off = boxes_from({"iris_r": [20, 20, 60, 60]})
        found, _ = features.find(self.figure, off, sure=tuple(off))
        self.assertEqual(found.eyes["r"]["iris"], self.marks.eyes["r"]["iris"])
        self.assertIn("not inside her eye's opening", " ".join(found.notes))
        for bad, words in (({"eye_l": (10, 10, 60, 40)}, "go together"), ({"ear_r": (10, 10, 60, 40)}, "go together"),
                           ({"mouth": (10, 10, 12, 11)}, "too small"), ({}, "No box was drawn"),
                           ({"eye_l": (100, 300, 160, 340), "eye_r": (200, 300, 260, 340), "mouth": (150, 200, 210, 220)},
                            "below her eyes")):
            with self.assertRaises(ForgeError) as caught:
                boxes_from(bad)
            self.assertIn(words, str(caught.exception))

    def test_ears_drawn_by_hand_are_kept_to_their_boxes(self):
        self.assertEqual(len(self.marks.ears), 2)
        tops = []
        for x0, y0, x1, y1 in self.marks.ears:              # a box round only the top half of each ear
            tops.append([x0 - 3, y0 - 3, x1 + 3, (y0 + y1) // 2])
        boxes = boxes_from({"ear_l": tops[1], "ear_r": tops[0]})
        found, extra = features.find(self.figure, boxes, sure=tuple(boxes))
        for box, was, top, mask in zip(found.ears, self.marks.ears, tops, extra["ears"]):
            self.assertEqual(box[1], was[1])
            self.assertLessEqual(box[3], top[3], "nothing of the ear below the box")
            self.assertGreater(mask.sum(), 200)
        elsewhere = boxes_from({"ear_l": [20, 800, 60, 860], "ear_r": [580, 800, 620, 860]})
        found, extra = features.find(self.figure, elsewhere, sure=tuple(elsewhere))
        self.assertEqual((found.ears, extra["ears"]), ([], []), "boxes round nothing above her eyes give no ears")


def _box(shape, x0, y0, x1, y1):
    out = np.zeros(shape, bool)
    out[y0:y1, x0:x1] = True
    return out


def covers(part, size):
    """Where a part is solid, as a picture the size of her drawing."""
    picture, (x, y) = part
    out = np.zeros((size[1], size[0]), bool)
    ph, pw = picture.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + pw, size[0]), min(y + ph, size[1])
    out[y0:y1, x0:x1] = picture[y0 - y:y1 - y, x0 - x:x1 - x, 3] > 128
    return out


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class FineLashes(unittest.TestCase):
    """A small head with a lot of hair and fine brown lashes (a real drawing from a drawing model): the usual
    way saw one eye or none, and pointing her eyes out did not help."""

    @classmethod
    def setUpClass(cls):
        im = np.full((900, 800, 3), (200, 215, 245), np.uint8)              # skin, on a figure 800 wide
        cls.at = ((340, 400), (470, 400))
        for cx, cy in cls.at:
            cv2.ellipse(im, (cx, cy + 14), (26, 20), 0, 0, 360, (250, 250, 250), -1, cv2.LINE_AA)
            cv2.circle(im, (cx, cy + 14), 13, (230, 170, 120), -1, cv2.LINE_AA)
            cv2.ellipse(im, (cx, cy + 10), (30, 18), 0, 196, 344, (40, 62, 110), 4, cv2.LINE_AA)
        cls.solid = np.ones(im.shape[:2], bool)
        cls.lab = features.lab_of(im)

    def test_the_usual_way_alone_does_not_see_them(self):
        self.assertIsNone(features._pair_of(self.lab, self.solid))

    def test_they_are_found_by_looking_for_finer_paler_lashes(self):
        left, right = features.find_eye_pair(self.lab, self.solid)
        for stroke, (cx, cy) in zip((left, right), self.at):
            self.assertLess(abs((stroke[0] + stroke[2]) / 2 - cx), 8)
            self.assertGreater(stroke[2] - stroke[0], 40, "the whole lash, not a piece of it")

    def test_eyes_pointed_out_by_hand_are_found_too(self):
        hints = marks_from([self.at[0], self.at[1], (405, 480)])
        left, right = features.find_eye_pair(self.lab, self.solid, {"l": hints["eye_l"], "r": hints["eye_r"]})
        self.assertLess(abs((left[0] + left[2]) / 2 - self.at[0][0]), 8)
        self.assertLess(abs((right[0] + right[2]) / 2 - self.at[1][0]), 8)
        wide = sorted((left[2] - left[0], right[2] - right[0]))
        self.assertLessEqual(wide[1], 1.25 * wide[0], "two lashes about as wide as each other")

    def test_a_drawing_with_no_eyes_still_says_so_in_plain_words(self):
        blank = features.lab_of(np.full((900, 800, 3), (200, 215, 245), np.uint8))
        with self.assertRaises(RigError) as said:
            features.find_eye_pair(blank, self.solid)
        self.assertIn("Point her eyes and mouth out", str(said.exception))


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Harder(unittest.TestCase):
    """Things that went wrong on real drawings from a drawing model, each kept here so it cannot come back."""

    @classmethod
    def setUpClass(cls):
        cls.drawing = critter.fancy()
        cls.back = cutout.background_colour(cls.drawing)
        cls.figure, cls.note = cutout.cut(cls.drawing)
        cls.marks, cls.extra = features.find(cls.figure)
        cls.parts = layers.split(cls.figure, cls.marks, cls.extra, back=cls.back)
        cls.solid = cls.figure[..., 3] > 128

    def test_a_white_edge_round_her_is_cut_away_with_the_background(self):
        self.assertTrue(np.allclose(self.back, critter.FANCY_BACK, atol=2))
        white = (self.drawing.min(axis=2) >= 254)
        backs = (np.abs(self.drawing.astype(np.int16) - np.array(critter.FANCY_BACK)).max(axis=2) <= 2).astype(np.uint8)
        edge = white & (cv2.dilate(backs, np.ones((15, 15), np.uint8)) > 0)
        self.assertGreater(edge.sum(), 5000, "the drawing has its white edge")
        outer = edge & ~_box(self.solid.shape, 230, 430, 410, 600)
        self.assertLess((outer & self.solid).sum() / outer.sum(), 0.02, "the cut-out leaves none of it round her")
        whole = np.zeros_like(self.solid)                   # and where her hair and neck ring some background in,
        for part in self.parts.values():                    # that patch and its white edge are in none of her parts
            whole |= covers(part, critter.SIZE)
        self.assertLess((edge & whole).sum() / edge.sum(), 0.02)
        self.assertLess(((backs > 0) & whole).sum(), 40, "no background is left in her")
        self.assertFalse(whole[520, 262] or whole[520, 378], "beside her neck is see-through")
        for x, y in ((320, 340), (320, 800), (205, 450)):
            self.assertTrue(self.solid[y, x], "she herself is all there")

    def test_white_fur_and_pale_skin_inside_her_are_kept(self):
        whole = np.zeros_like(self.solid)
        for part in self.parts.values():
            whole |= covers(part, critter.SIZE)
        for x, y in critter.FUR_AT:
            self.assertTrue(self.solid[y - 6:y + 7, x - 3:x + 4].all(), "the fur in her ear was not cut away")
            self.assertTrue(whole[y - 6:y + 7, x - 3:x + 4].all(), "and it is in one of her parts")
        skin = self.solid[300:400, 250:390]
        self.assertGreater(skin.mean(), 0.995, "no holes in her face")

    def test_pale_irises_are_found_in_both_eyes_at_their_own_size(self):
        for side, (cx, cy) in zip("lr", critter.EYES):
            x0, y0, x1, y1 = self.marks.eyes[side]["iris"]
            self.assertTrue(20 <= x1 - x0 <= 34, f"her {side} iris is iris-sized, not her whole eye ({x1 - x0} wide)")
            self.assertLess(abs((x0 + x1) / 2 - cx), 5)
            self.assertIn(f"iris_{side}", self.parts)
            self.assertIn(f"white_{side}", self.parts)

    def test_a_trim_in_her_hairs_colour_stays_on_her_shirt(self):
        hair = covers(self.parts["hair"], critter.SIZE)
        band = hair[critter.BAND[0]:critter.BAND[1], 240:400]
        self.assertLess(band.mean(), 0.03, "the trim between her locks is not part of her hair")
        body = covers(self.parts["body"], critter.SIZE)
        self.assertGreater(body[critter.BAND[0] + 4:critter.BAND[1] - 4, 250:390].mean(), 0.97, "it is on her body")
        for x in (205, 435):
            self.assertTrue(hair[700 - 4:700 + 5, x - 4:x + 5].all(), "the locks lying over the trim are hair")
        self.assertTrue(hair[240, 320], "and so is the hair on her head")

    def test_brows_are_lifted_only_when_both_sit_alike(self):
        for alike in (True, False):
            drawing = critter.with_brows(alike)
            figure, _ = cutout.cut(drawing)
            marks, extra = features.find(figure)
            parts = layers.split(figure, marks, extra, back=cutout.background_colour(drawing))
            lifted = sorted(name for name in parts if name.startswith("brow"))
            if alike:
                self.assertEqual(lifted, ["brow_l", "brow_r"])
                for side, (cx, cy) in zip("lr", critter.EYES):
                    self.assertTrue(inside((cx, cy - 32), marks.brows[side], slack=3))
            else:                                           # one is only a crease on her lid: neither is lifted
                self.assertEqual(lifted, [])
                self.assertTrue(any("brows were not clear enough" in note for note in marks.notes))


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Whole(unittest.TestCase):
    def test_a_drawing_becomes_a_rig_folder_with_everything_in_it(self):
        home = Path(tempfile.mkdtemp())
        said = []
        made = pipeline.make(critter.picture(), "Made here", home / "rig", work=home / "work", progress=said.append,
                             credits=pipeline.credit_lines("Grok by xAI", "Someone"))
        self.assertEqual({p.name for p in made.folder.iterdir()}, {"rig.json", "sheet.png", "preview.png", "CREDITS.txt"})
        rig = rigs.read(made.folder)
        self.assertEqual(rig.name, "Made here")
        self.assertEqual(json.loads((made.folder / "rig.json").read_text(encoding="utf-8"))["format"], "Rig2D")
        credits = (made.folder / "CREDITS.txt").read_text(encoding="utf-8")
        self.assertIn("AI-generated character art.\nConcept art made with Grok by xAI.\nBrought to KaliburForge by "
                      "Someone.", credits)
        self.assertEqual(rig.credits[:2], ["AI-generated character art.", "Concept art made with Grok by xAI."])
        names = [p.name for p in rig.parts]
        self.assertEqual(len(names), len(set(names)))
        self.assertLessEqual({"mouth", "mouth_a", "mouth_i", "mouth_u", "mouth_e", "mouth_o"}, set(names))
        self.assertEqual([e["side"] for e in rig.eyes], ["l", "r"])
        self.assertEqual({s["name"] for s in rig.sways}, {"hair", "ear_l", "ear_r"})
        self.assertEqual(rig.part("hair").carry, "hang")
        self.assertEqual(rig.part("body").carry, "neck")
        w, h = rig.canvas
        self.assertGreater(w, critter.SIZE[0], "room was added at her sides for her hair to swing into")
        sheet = imread(made.folder / "sheet.png")
        for part in rig.parts:
            x, y, pw, ph = part.box
            self.assertTrue(0 <= x and 0 <= y and x + pw <= sheet.shape[1] and y + ph <= sheet.shape[0], part.name)
        self.assertEqual({p.name for p in (home / "work").iterdir()},
                         {"1_cut_out.png", "2_found.jpg", "3_parts.png", "4_together.png", "marks.json", "notes.txt"})
        self.assertGreaterEqual(len(said), 5, "each step was said as it began")
        still = pipeline.make(critter.picture(), "Still", home / "still", sway=0.0)
        self.assertTrue(all(s["reach"] == 0 for s in still.rig.sways), "sway can be turned right down")

    def test_who_her_art_is_by_is_always_written(self):
        from kalibur2d import __version__
        self.assertEqual(pipeline.credit_lines("Grok by xAI", "Someone"),
                         ["AI-generated character art.", "Concept art made with Grok by xAI.",
                          "Brought to KaliburForge by Someone."])
        self.assertEqual(pipeline.credit_lines(), ["AI-generated character art."])
        self.assertEqual(pipeline.credit_lines("An Artist", ai=False), ["Concept art by An Artist."])
        self.assertEqual(pipeline.credit_lines(ai=False), [])
        self.assertEqual(pipeline.credit_lines(ai=False, used={}),
                         [f"Made into a character by KaliburForge {__version__}, by its own ways, with no AI model."])
        used = pipeline.credit_lines(used={"drawing": "a-drawing-model", "secretary": "a-secretary"})[-1]
        self.assertEqual(used, f"Made into a character by KaliburForge {__version__}, using the secretary a-secretary; "
                               "the drawing model a-drawing-model.")

    def test_a_drawing_too_small_or_with_no_name_is_turned_down_in_plain_words(self):
        home = Path(tempfile.mkdtemp())
        with self.assertRaises(RigError) as caught:
            pipeline.make(np.zeros((300, 300, 3), np.uint8), "Small", home / "a")
        self.assertIn("too small", str(caught.exception))
        with self.assertRaises(RigError) as caught:
            pipeline.make(critter.picture(), "  ", home / "b")
        self.assertIn("needs a name", str(caught.exception))
        self.assertFalse((home / "a").exists() or (home / "b").exists(), "nothing was written")


if __name__ == "__main__":
    unittest.main(verbosity=2)
