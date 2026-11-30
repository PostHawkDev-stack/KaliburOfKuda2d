# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Writes the made-up test critter's rig to rigs/test-critter, so the program can be tried with no art of your
own. She is drawn by code (tests/support/critter.py) and made into a rig by KaliburForge's own steps. Needs numpy
and OpenCV.

    python tools/make_test_rig.py [--home FOLDER]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    from kalibur2d_app.paths import Places
    from kaliburforge import pipeline
    from kaliburforge.forge import set_aside
    from support import critter
    places = Places(argv[argv.index("--home") + 1] if "--home" in argv else None)
    target = places.rigs / "test-critter"
    if target.exists():
        set_aside(target)
    made = pipeline.make(critter.picture(), "Test critter", target,
                         credits=["A made-up test character, drawn by KaliburOfKuda's own code."])
    print(f"The test critter's rig is in {made.folder}.")
    print("In KaliburOfKuda, press \"Choose rig folder...\" and pick that folder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
