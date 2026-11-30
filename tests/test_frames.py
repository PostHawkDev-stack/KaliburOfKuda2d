# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Pictures over a colour (kalibur2d/frames.py), and making them for the window (kalibur2d_app/display.py).
Colours need nothing but Python; pictures need numpy and OpenCV."""
import base64
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402
from kalibur2d.frames import colour_text, parse_colour  # noqa: E402


class Colours(unittest.TestCase):
    def test_colours_both_ways(self):
        self.assertEqual(parse_colour("#00FF00"), (0, 255, 0))
        self.assertEqual(parse_colour("ff8000"), (0, 128, 255), "blue, green, red")
        self.assertEqual(parse_colour("#f0a"), (170, 0, 255))
        self.assertEqual(colour_text((0, 128, 255)), "#FF8000")
        for bad in ("green", "#12345", "", None, "#GGGGGG"):
            with self.assertRaises(ValueError):
                parse_colour(bad)


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Pictures(unittest.TestCase):
    def frame(self):
        import numpy as np
        rng = np.random.default_rng(5)
        a = rng.integers(0, 256, (37, 53), dtype=np.uint8)
        straight = rng.integers(0, 256, (37, 53, 3), dtype=np.uint8)
        colours = (straight.astype(np.float32) * a[..., None] / 255 + 0.5).astype(np.uint8)   # premultiplied
        return np.dstack([colours, a])

    def test_over_a_colour_matches_the_sum_within_one_step(self):
        import numpy as np
        from kalibur2d.frames import over_colour
        f = self.frame()
        for bgr in ((0, 255, 0), (12, 200, 99), (255, 255, 255), (0, 0, 0)):
            out = over_colour(f, bgr)
            want = f[..., :3].astype(np.float64) + np.array(bgr) * (1 - f[..., 3:4] / 255.0)
            self.assertLessEqual(float(np.abs(out - want).max()), 1.0, bgr)
            self.assertEqual(out.shape, (37, 53, 3))
        rgb = over_colour(f, (12, 200, 99), rgb=True)
        self.assertTrue(np.array_equal(rgb, over_colour(f, (12, 200, 99))[..., ::-1]))

    def test_ppm_and_png_for_the_window(self):
        import cv2
        import numpy as np
        from kalibur2d_app.display import png_text, ppm
        rgb = np.ascontiguousarray(self.frame()[..., :3])
        data = ppm(rgb)
        self.assertTrue(data.startswith(b"P6\n53 37\n255\n"))
        self.assertEqual(len(data), len(b"P6\n53 37\n255\n") + 53 * 37 * 3)
        back = cv2.imdecode(np.frombuffer(base64.b64decode(png_text(rgb)), np.uint8), cv2.IMREAD_COLOR)
        self.assertTrue(np.array_equal(back[..., ::-1], rgb), "the PNG holds the same picture")


if __name__ == "__main__":
    unittest.main()
