# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Tries each of the maker's models once and says, in plain words, how it went. Needs numpy and OpenCV.

    python tools/check_maker.py [--home FOLDER] [--look]

--look only lists what is here (no model is started). Otherwise, in turn:
1. what is set up (the same list as the Forge's "Check what is here");
2. the painting helper says what it runs on, for the drawing model's card and the finishing card;
3. the secretary is started and asked for a job sheet for the made-up test critter, then asked to point at her;
4. the drawing model draws one picture from that job sheet and the critter's sketch, then draws it again from
   that drawing with one thing changed (what happens when a drawing is sent back at gate 1);
5. the cut-out model cuts the test critter out;
6. the drawing model repaints a hidden patch on the finishing card;
7. a rig is made from the test critter by our own ways.

Everything it makes goes to logs/maker_check/<when>/ (pictures you can look at), and the report to
logs/maker_check.txt: send that file if something fails.
"""
import os
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    from kalibur2d.errors import RigError
    from kalibur2d.imaging import imwrite
    from kalibur2d_app.paths import Places
    from kaliburforge import pipeline, secretary, setup
    from kaliburforge.errors import ForgeError
    from kaliburforge.forge import Forge
    from support import critter
    places = Places(argv[argv.index("--home") + 1] if "--home" in argv else None)
    out = places.logs / "maker_check" / time.strftime("%Y%m%d-%H%M%S")     # each check keeps its own pictures
    out.mkdir(parents=True, exist_ok=True)
    lines = [f"KaliburForge maker check  {time.strftime('%Y-%m-%d %H:%M:%S')}", ""]

    def say(words=""):
        print(words, flush=True)
        lines.append(words)

    try:
        forge = Forge(places, log=lambda words: None)
    except ForgeError as e:
        say(str(e))
        return 1
    forge.progress = lambda share, words: print(f"     ... {words}", flush=True)
    report, found = forge.report()
    say("WHAT IS HERE")
    for ok, words in report:
        say(("  ok   " if ok else "  --   " if ok is False else "       ") + words)
    say(setup.ready_words(report))
    failed = 0

    def step(title, work):
        nonlocal failed
        say("")
        say(title)
        started = time.time()
        try:
            for words in work() or []:
                say("  " + str(words))
            say(f"  It worked ({time.time() - started:.0f} s).")
            return True
        except (ForgeError, RigError) as e:
            failed += 1
            say(f"  It did not work: {e}")
            if getattr(e, "said", ""):
                say("  What the program itself said: " + e.said.replace("\n", "\n    "))
        except Exception:
            failed += 1
            say("  It did not work, in a way that was not foreseen:\n    " +
                traceback.format_exc().replace("\n", "\n    "))
        return False

    if "--look" not in argv:
        picture, sketch = out / "critter.png", out / "critter_sketch.png"
        imwrite(picture, critter.picture())
        imwrite(sketch, critter.sketch())
        size = (critter.SIZE[0], critter.SIZE[1])
        state = {"sheet": secretary.plain_sheet("long brown hair, green eyes, cat ears, blue shirt")}

        def helpers():
            said = []
            for which in ("brain", "finish"):
                painter = forge.painter(which)
                if painter is None:
                    raise ForgeError("The maker's Python is not set up (\"Set up the maker.bat\").")
                hello = painter.hello()
                said.append(f"For the {'drawing model' if which == 'brain' else 'finishing touches'}: "
                            f"{hello['runs_on']} (PyTorch {hello.get('torch')}).")
                missing = [k for k, v in (hello.get("have") or {}).items() if v is None and k != "torchvision"]
                if missing:
                    said.append("Not installed in the maker's Python: " + ", ".join(missing) + ".")
            return said

        def ask_secretary():
            server = forge.secretary()
            if server is None:
                raise ForgeError("The secretary is not set up (llama-server or its model is missing).")
            state["sheet"] = secretary.job_sheet(server, "long brown hair, green eyes, cat ears, blue shirt", sketch)
            hints = secretary.point_at(server, picture, size)
            return [f"Its job sheet: {state['sheet']}", f"It pointed at: {hints}"]

        def draw():
            if found.brain is None:
                raise ForgeError("There is no drawing model in models/brain.")
            positive, negative = secretary.prompt_of(state["sheet"])
            painter = forge.painter("brain")
            made = painter.draw(found.brain, positive, negative, out / "drawing", config=found.brain_config,
                                sketch=sketch if found.sketch else None, sketch_model=found.sketch,
                                size=(768, 1088), steps=24, seed=1, hold=forge.settings.get("sketch_hold"),
                                until=forge.settings.get("sketch_until"))
            state["drawing"] = made[0]
            return [f"Told to draw: {positive}", f"Drawn: {made[0]}",
                    "Look at it: is it a cat-eared girl in a blue shirt, facing you?"]

        def redraw():
            if "drawing" not in state:
                raise ForgeError("There is no drawing to draw again (the step before did not work).")
            positive, negative = secretary.prompt_of(dict(state["sheet"], extras=["red scarf"]))
            made = forge.painter("brain").draw(found.brain, positive, negative, out / "drawing",
                                               config=found.brain_config, size=(768, 1088), steps=24, seed=2,
                                               redraw=state["drawing"])
            return [f"Drawn again: {made[0]}", "Look at it: the same girl, now with a red scarf?"]

        def repaint():
            import numpy as np
            if found.brain is None:
                raise ForgeError("There is no drawing model in models/brain.")
            painter = forge.painter("finish")
            painter.work = out
            painter.brain = {"model": found.brain, "config": str(found.brain_config or "") or None,
                             "negative": secretary.prompt_of(state["sheet"])[1]}
            painter.words = "blue shirt"
            colour = critter.picture()
            hidden = np.zeros(colour.shape[:2], bool)
            hidden[650:760, 250:390] = True                 # a patch of her shirt, painted afresh
            painted = painter.repaint(colour, hidden)
            imwrite(out / "repainted.png", painted)
            if not np.array_equal(painted[~hidden], colour[~hidden]):
                raise ForgeError("More than the hidden patch was changed.")
            return [f"Repainted: {out / 'repainted.png'}",
                    "Look at it: the patch in the middle of her shirt should be shirt, not a hole or a face."]

        def cut():
            if found.cutout is None:
                raise ForgeError("There is no cut-out model in models/cutout.")
            painter = forge.painter("finish")
            painter.work = out
            masks = painter.cut(found.cutout, picture, {"figure": (0, 0, size[0], size[1])})
            share = float(masks["figure"].mean())
            imwrite(out / "cut_figure.png", masks["figure"].astype("uint8") * 255)
            if not 0.2 < share < 0.8:
                raise ForgeError(f"Its mask covers {share:.0%} of the picture, which cannot be right.")
            return [f"Its mask covers {share:.0%} of the picture (she fills about half of it)."]

        def rig():
            made = pipeline.make(critter.picture(), "Maker check critter", out / "rig", work=out / "work")
            return made.notes + [f"Her rig: {made.folder}"]

        try:
            step("THE PAINTING HELPER", helpers)
            step("THE SECRETARY", ask_secretary)
            step("THE DRAWING MODEL", draw)
            step("THE DRAWING MODEL, DRAWING AGAIN FROM ITS LAST DRAWING", redraw)
            step("THE CUT-OUT MODEL", cut)
            step("REPAINTING WHAT IS HIDDEN (the drawing model, on the finishing card)", repaint)
            step("A RIG FROM THE TEST CRITTER (our own ways)", rig)
        finally:
            forge.close()
        say("")
        say("Everything that was tried worked." if not failed else
            f"{failed} step{'s' if failed != 1 else ''} did not work. Send logs/maker_check.txt to whoever is "
            "helping you.")
    (places.logs / "maker_check.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nThis report is in {places.logs / 'maker_check.txt'}; what was made is in {out}.")
    if "--look" not in argv and sys.stdout.isatty() and hasattr(os, "startfile"):
        try:
            os.startfile(str(out))                          # the folder of pictures, opened for looking at
        except OSError:
            pass
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
