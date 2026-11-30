# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Make one of your characters the default character: the one that comes with KaliburOfKuda and is opened when
no rig has been chosen yet. Needs numpy and OpenCV.

    python tools/make_default.py [RIG] [--name "Her name"] [--home FOLDER]

RIG is a folder in rigs/ (its name, or its whole path). With none given, the rigs are listed and you choose.
She is copied to default/<her name>/: your own copy in rigs/ is not touched. default/ is shared with the
program, so everything in her folder goes to everyone who gets KaliburOfKuda: her pictures, and her CREDITS.txt.
A character with no credits is turned down. A default character already there is moved to rigs/ (never deleted).
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

FILES = ("rig.json", "sheet.png", "preview.png", "CREDITS.txt")
MODELS_NOTE = ("The models named above are not part of KaliburOfKuda and do not come with it: THIRD_PARTY.md names "
               "each one and its licence.")
BAD_IN_NAMES = '<>:"/\\|?*'


def make_default(places, source, name=None, say=print):
    """Copy the rig in `source` to default/<name>/ as the one default character. Gives her new folder.
    RigError or ForgeError in plain words when it cannot be done; nothing is changed then."""
    from kalibur2d import rig as rigs
    from kaliburforge import packer
    from kaliburforge.errors import ForgeError
    from kaliburforge.forge import unused
    source = Path(source)
    rig = rigs.read(source)                                 # RigError in plain words if she is not a whole rig
    name = " ".join(str(name or rig.name).split())
    if not name or any(c in BAD_IN_NAMES for c in name) or name.endswith("."):
        raise ForgeError(f"\"{name}\" cannot be a folder's name. Give her a name without any of {BAD_IN_NAMES}")
    if rig.sheet != "sheet.png":
        raise ForgeError(f"Her sheet of pictures is called {rig.sheet}, not sheet.png, so she was not packed by "
                         "KaliburForge. Pack her with KaliburForge first.")
    missing = [f for f in FILES if not (source / f).is_file()]
    if missing:
        raise ForgeError(f"Her folder has no {' or '.join(missing)}. A default character is shared with her rig, "
                         "her sheet, her preview and her credits: pack her with KaliburForge first.")
    from kaliburforge.jobs import named_again
    credits = named_again([line for line in rig.credits if line.strip()])
    if not credits:
        raise ForgeError("She has no credits. A character that is shared says who her art is by (and that it is "
                         "AI-generated, if it is): give her credit in KaliburForge and pack her again.")
    if any(line.startswith("Made into a character by KaliburForge") and "using" in line for line in credits) \
            and MODELS_NOTE not in credits:
        credits.append(MODELS_NOTE)
    home = Path(places.default)
    target = home / name
    aside = []
    if home.is_dir():
        for old in sorted(p for p in home.iterdir() if p.is_dir()):         # one default character, no more
            Path(places.rigs).mkdir(parents=True, exist_ok=True)
            kept = unused(Path(places.rigs) / f"{old.name} (default before {time.strftime('%Y%m%d-%H%M%S')})")
            try:
                old.replace(kept)
            except OSError as e:
                raise ForgeError(f"The default character already there, \"{old.name}\", could not be moved to "
                                 f"rigs: something has her folder open. Close it and try again. "
                                 f"({e.strerror or e})") from None
            aside.append(kept)
            say(f"The default character that was there, \"{old.name}\", is now in rigs as \"{kept.name}\".")
    target.mkdir(parents=True)
    for f in ("sheet.png", "preview.png"):
        shutil.copyfile(source / f, target / f)
    rig.name, rig.credits = name, credits
    rigs.write(rig, target)
    packer.write_credits(target, name, credits)
    rigs.read(target)                                       # read back whole, or said now
    say(f"\"{name}\" is the default character now: {target}")
    return target


def choose(places, ask=input, say=print):
    """Ask which of the rigs in rigs/ is meant. Gives her folder, or None."""
    from kalibur2d import rig as rigs
    from kalibur2d.errors import RigError
    found = []
    if Path(places.rigs).is_dir():
        for folder in sorted(p for p in Path(places.rigs).iterdir() if p.is_dir()):
            try:
                rigs.read(folder)
            except RigError:
                continue
            found.append(folder)
    if not found:
        say("There are no characters in rigs yet. Make one with KaliburForge first.")
        return None
    say("Your characters:")
    for n, folder in enumerate(found, 1):
        say(f"  {n}  {folder.name}")
    answer = ask("Which one is to be the default character? Type her number (or nothing to stop): ").strip()
    if not answer.isdigit() or not 1 <= int(answer) <= len(found):
        say("Nothing was changed.")
        return None
    return found[int(answer) - 1]


def main(argv=None, ask=input):
    from kalibur2d import rig as rigs
    from kalibur2d.errors import RigError
    from kalibur2d_app.paths import Places
    from kaliburforge.errors import ForgeError
    parser = argparse.ArgumentParser(description="Make one of your characters the default character.")
    parser.add_argument("rig", nargs="?", default=None)
    parser.add_argument("--name", default=None, help="the name she is shared under (her own name if not given)")
    parser.add_argument("--home", default=None)
    args = parser.parse_args(argv)
    places = Places(args.home)
    if args.home:                                           # trying it out somewhere else: nothing here is touched
        places.default = places.home / "default"
    asked = args.rig is None
    try:
        if asked:
            source = choose(places, ask)
            if source is None:
                return 1
        else:
            source = Path(args.rig)
            if not source.is_dir() and (Path(places.rigs) / args.rig).is_dir():
                source = Path(places.rigs) / args.rig
        name = args.name
        if asked and name is None:
            mine = rigs.read(source).name
            print("\nEverything in her folder is shared with the program: her pictures, and these credits:")
            for line in rigs.read(source).credits or ["(none)"]:
                print(f"  {line}")
            typed = ask(f"\nThe name she is shared under (nothing keeps \"{mine}\"): ").strip()
            name = typed or mine
            if ask(f"Make \"{name}\" the default character? Type yes: ").strip().lower() not in ("yes", "y"):
                print("Nothing was changed.")
                return 1
        make_default(places, source, name)
    except (ForgeError, RigError) as e:
        print(f"\nIt could not be done: {e}")
        return 1
    print("Your own copy in rigs is as it was. Run the tests once more: they check a default character's folder.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
