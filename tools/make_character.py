# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Make a character's rig from a finished drawing, from a command line (the Forge's window does the same with
buttons). Needs numpy and OpenCV.

    python tools/make_character.py PICTURE --name "Her name" [--made-with "Grok by xAI"] [--by You] [--not-ai]
                                   [--plain] [--home FOLDER]

--plain uses none of the models, only KaliburForge's own ways. The rig is written to rigs/<her name>/, and what
was done at each step to jobs/<her name>/work/ (pictures you can look at).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main(argv=None):
    from kalibur2d.errors import RigError
    from kalibur2d_app.paths import Places
    from kaliburforge.errors import ForgeError
    from kaliburforge.forge import Forge
    parser = argparse.ArgumentParser(description="Make a character's rig from a finished drawing.")
    parser.add_argument("picture")
    parser.add_argument("--name", required=True)
    parser.add_argument("--made-with", default="", help="who or what made her art: an artist, or an AI tool (\"Grok by xAI\")")
    parser.add_argument("--by", default="", help="who brought it to KaliburForge (you)")
    parser.add_argument("--not-ai", action="store_true", help="her art was drawn by a person")
    parser.add_argument("--plain", action="store_true", help="use none of the models")
    parser.add_argument("--home", default=None)
    args = parser.parse_args(argv)
    places = Places(args.home)
    try:
        forge = Forge(places, log=print)
    except ForgeError as e:
        print(f"\nIt could not be done: {e}")
        return 1
    if args.plain:
        for key in ("use_secretary", "use_brain", "use_finish"):
            forge.settings.values[key] = False
    try:
        job = forge.job(args.name)
        job.data.update(finished=True, credit={"ai": not args.not_ai, "with": args.made_with, "by": args.by})
        job.take_sketch(args.picture)
        forge.draw(job)
        forge.approve(job)
        made = forge.make_rig(job)
        target = forge.pack(job)
    except (ForgeError, RigError) as e:
        print(f"\nIt could not be done: {e}")
        return 1
    finally:
        forge.close()
    print(f"\n{args.name} is ready: {target}")
    for note in made.notes:
        print("  - " + note)
    print(f"Pictures of each step are in {job.work}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
