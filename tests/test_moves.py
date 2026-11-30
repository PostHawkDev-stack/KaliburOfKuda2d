# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""How places move (kalibur2d/mesh.py, moves.py): a part's mesh, the head's turn, the bones and their shares."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

if support.DRAWS:
    import numpy as np
    from kalibur2d import mesh, moves


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Mesh(unittest.TestCase):
    def test_a_mesh_covers_all_that_is_drawn_and_no_more_than_a_cell_beyond(self):
        alpha = np.zeros((60, 90), np.uint8)
        alpha[10:30, 20:70] = 255
        alpha[40:55, 5:15] = 255                       # a second piece, apart from the first
        places, triangles = mesh.lattice(alpha, 8)
        self.assertEqual(triangles.shape[1], 3)
        self.assertLess(int(triangles.max()), len(places))
        cover = np.zeros_like(alpha, bool)
        for tri in places[triangles]:
            x0, y0 = np.floor(tri.min(axis=0)).astype(int)
            x1, y1 = np.ceil(tri.max(axis=0)).astype(int)
            cover[y0:y1, x0:x1] = True                  # each pair of triangles fills its cell
        self.assertTrue(cover[alpha > 0].all(), "every drawn pixel is inside the mesh")
        self.assertLess(cover.sum(), 4.0 * (alpha > 0).sum(), "and the mesh is not the whole picture")
        self.assertFalse(cover[35, 40], "the gap between the two pieces is not bridged")
        self.assertTrue((places[:, 0] <= 90).all() and (places[:, 1] <= 60).all())

    def test_an_empty_picture_has_no_mesh(self):
        places, triangles = mesh.lattice(np.zeros((20, 20), np.uint8), 8)
        self.assertEqual((len(places), len(triangles)), (0, 0))


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Turn(unittest.TestCase):
    centre, size = (100.0, 100.0), (50.0, 60.0)

    def test_the_middle_turns_and_the_outline_stays(self):
        yaw = moves.YAW_MOST
        angles = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        outline = np.stack([100 + 50 * np.cos(angles), 100 + 60 * np.sin(angles)], 1)
        moved = moves.turn(outline, self.centre, self.size, 1.0, yaw, 0.0)
        self.assertLess(np.abs(moved - outline).max(), 0.05, "the head's outline does not move")
        middle = moves.turn(np.array([[100.0, 100.0]]), self.centre, self.size, 1.0, yaw, 0.0)[0]
        self.assertAlmostEqual(middle[0] - 100, 50 * math.sin(yaw), places=3)
        self.assertAlmostEqual(middle[1], 100.0, places=6)
        outside = np.array([[10.0, 10.0], [190.0, 100.0]])
        self.assertTrue(np.array_equal(moves.turn(outside, self.centre, self.size, 1.0, yaw, 0.2), outside))

    def test_nothing_folds_and_a_turn_back_is_a_mirror(self):
        xs = np.linspace(52, 148, 60)
        row = np.stack([xs, np.full_like(xs, 110.0)], 1)
        for yaw in (-moves.YAW_MOST, moves.YAW_MOST, 0.5):
            moved = moves.turn(row, self.centre, self.size, 1.0, yaw, 0.1)
            self.assertTrue((np.diff(moved[:, 0]) > 0).all(), "places stay in order along a row")
        right = moves.turn(row, self.centre, self.size, 1.0, 0.15, 0.0)
        left = moves.turn(row[::-1], self.centre, self.size, 1.0, -0.15, 0.0)
        self.assertTrue(np.allclose(right[:, 0] - 100, -(left[:, 0] - 100), atol=1e-9))

    def test_a_bigger_shell_carries_its_part_a_little_further(self):
        near = moves.turn_of((100.0, 100.0), self.centre, self.size, 1.0, 0.15, 0.0)[0]
        over = moves.turn_of((100.0, 100.0), self.centre, self.size, 1.1, 0.15, 0.0)[0]
        self.assertGreater(over, near)
        self.assertEqual(moves.turn_of((100.0, 100.0), self.centre, self.size, 0.0, 0.15, 0.0), (0.0, 0.0))


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class Bones(unittest.TestCase):
    def test_shares_add_up_and_pass_smoothly_from_head_to_chest(self):
        places = np.stack([np.full(50, 100.0), np.linspace(50, 400, 50)], 1)
        for carry in ("head", "neck", "body", "hang"):
            shares = moves.shares(carry, places, chin=150, collar=200, drop=180)
            self.assertTrue(np.allclose(shares.sum(axis=1), 1.0), carry)
            self.assertTrue((shares >= 0).all(), carry)
        neck = moves.shares("neck", places, 150, 200, 180)
        self.assertEqual(tuple(neck[0]), (1.0, 0.0, 0.0), "above the chin: the head")
        self.assertEqual(tuple(neck[-1]), (0.0, 0.0, 1.0), "below the collar: the chest")
        hang = moves.shares("hang", places, 150, 200, 180)
        self.assertTrue((np.diff(hang[:, 2]) >= -1e-12).all(), "more and more the chest's, on the way down")
        with self.assertRaises(ValueError):
            moves.shares("wing", places, 1, 2, 3)

    def test_at_rest_nothing_moves_and_a_turn_goes_round_its_pivot(self):
        places = np.array([[10.0, 20.0], [50.0, 80.0]])
        still = moves.own_move((30, 30))
        self.assertTrue(np.allclose(moves.blend(places, [still] * 3, np.array([[0.2, 0.3, 0.5]] * 2)), places))
        quarter = moves.own_move((30.0, 30.0), roll=90)
        moved = places @ quarter[:, :2].T + quarter[:, 2]
        self.assertTrue(np.allclose(moved[0], (40.0, 10.0)), "a quarter turn clockwise on the screen, about the pivot")
        both = moves.after(moves.own_move((0, 0), shift=(5, 0)), quarter)
        self.assertTrue(np.allclose(places @ both[:, :2].T + both[:, 2], moved + (5, 0)))

    def test_hanging_runs_from_the_fixed_end_to_the_free_end_either_way_up(self):
        down = moves.hang([100, 150, 200, 260], 150, 250)
        self.assertEqual((down[0], down[1], down[-1]), (0.0, 0.0, 1.0))
        up = moves.hang([300, 250, 200], 250, 200)          # an ear: its root below its tip
        self.assertEqual(tuple(up), (0.0, 0.0, 1.0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
