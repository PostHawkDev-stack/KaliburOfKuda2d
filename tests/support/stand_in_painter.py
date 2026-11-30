# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""A stand-in for the painting helper (workers/paint_worker.py), for the checks: it talks the same way, with no
model behind it. "draw" gives the made-up test critter's drawing; "cut" gives each box filled; "repaint" gives the
picture back with the hidden place painted one flat colour. Needs numpy and OpenCV.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
MARK = "@@kalibur@@ "


def say(**answer):
    sys.stdout.write(MARK + json.dumps(answer) + "\n")
    sys.stdout.flush()


def main():
    import numpy as np
    from kalibur2d.imaging import imread, imwrite
    from support import critter
    print("a chatty line that is not an answer", flush=True)
    for line in sys.stdin:
        job = json.loads(line)
        do = job.get("do")
        if do == "bye":
            break
        if do == "hello":
            say(ok=True, runs_on="a stand-in, no card", device="cpu", half=False, torch="none", have={})
        elif do == "draw":
            out = Path(job["out"])
            out.mkdir(parents=True, exist_ok=True)
            say(progress=0.5, words="Drawing picture 1 of 1")
            path = out / f"drawing_{job['seed']}.png"
            imwrite(path, critter.picture())
            (out / "asked.json").write_text(json.dumps(job), encoding="utf-8")
            say(ok=True, pictures=[str(path)])
        elif do == "cut":
            picture = imread(job["picture"])
            out = Path(job["out"])
            masks = {}
            for name, (x0, y0, x1, y1) in job["boxes"].items():
                mask = np.zeros(picture.shape[:2], np.uint8)
                mask[y0:y1, x0:x1] = 255
                imwrite(out / f"{name}.png", mask)
                masks[name] = str(out / f"{name}.png")
            say(ok=True, masks=masks)
        elif do == "repaint":
            picture, mask = imread(job["picture"])[..., :3].copy(), imread(job["mask"])[..., 0]
            picture[mask > 127] = (10, 200, 10)
            imwrite(job["out"], picture)
            say(ok=True, picture=job["out"])
        elif do == "fail":
            say(ok=False, error="The stand-in was told to fail.")
        else:
            say(ok=False, error=f"The painting helper does not know how to \"{do}\".")


if __name__ == "__main__":
    main()
