# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Springs (kalibur2d/springs.py): they settle, overshoot when loose, stay steady when stiff, and move the same at
any picture rate. Needs nothing but Python."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402,F401  (finds the KaliburOfKuda folder)
from kalibur2d.springs import Spring


def run(spring, target, seconds, fps):
    path = []
    for _ in range(int(seconds * fps)):
        path.append(spring.step(target, 1.0 / fps))
    return path


class Springs(unittest.TestCase):
    def test_it_settles_on_its_target(self):
        s = Spring(7.0, 1.0)
        run(s, 2.0, 3.0, 30)
        self.assertAlmostEqual(s.x, 2.0, places=3)
        self.assertAlmostEqual(s.v, 0.0, places=3)

    def test_a_loose_spring_overshoots_a_firm_one_does_not(self):
        loose = run(Spring(6.5, 0.3), 1.0, 2.0, 60)
        firm = run(Spring(6.5, 1.0), 1.0, 2.0, 60)
        self.assertGreater(max(loose), 1.2, "it swings past")
        self.assertLessEqual(max(firm), 1.0 + 1e-6, "it eases in")

    def test_a_stiff_spring_stays_steady_even_with_long_steps(self):
        s = Spring(30.0, 0.16)           # Hana's antennae: quick and twangy
        for _ in range(40):
            s.step(1.0, 0.1)            # ten pictures a second: long steps
            self.assertLess(abs(s.x), 3.0)
        self.assertAlmostEqual(s.x, 1.0, places=2)

    def test_the_same_motion_at_30_and_60_pictures_a_second(self):
        a = run(Spring(5.0, 0.9), 1.0, 1.0, 30)[-1]
        b = run(Spring(5.0, 0.9), 1.0, 1.0, 60)[-1]
        self.assertAlmostEqual(a, b, delta=0.01)

    def test_a_kick_moves_it_and_it_comes_back(self):
        s = Spring(24.0, 0.25)
        s.kick(5.0)
        moved = max(abs(x) for x in run(s, 0.0, 0.3, 60))
        self.assertGreater(moved, 0.05)
        run(s, 0.0, 3.0, 60)
        self.assertAlmostEqual(s.x, 0.0, places=3)


if __name__ == "__main__":
    unittest.main()
