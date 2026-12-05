# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The clean-room rules, checked on every file that is shared. Needs nothing but Python.

KaliburOfKuda is our own work from the first line, under the MIT licence. These checks keep it so:
- every code file says whose it is on its first line;
- nothing of another avatar program is in it: none of their names for things in the code, none of their files;
- no line says it was taken from somewhere, and no other licence's words have crept in;
- nothing private is shared: no paths from anyone's computer, no art, no models, no settings, no logs;
- the only pictures shared are the one default character's (default/<name>/), with her credit beside them,
  and one short moving picture of her for the README (docs/makiyama.gif);
- PROVENANCE.md accounts for every shared file, and for nothing that is not there;
- the programs themselves never load the model libraries (only the painting helper does, in the maker's Python).
"""
import ast
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

ROOT = support.ROOT
HEADER = "# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md)."
KEPT_OUT = ("data", "logs", "rigs", "jobs", "models", "python", "BaseArt", "__pycache__", ".git", ".idea", ".vscode")
TEXT = (".py", ".md", ".bat", ".txt", ".json", "")          # "": LICENSE and .gitignore
# other avatar programs' own names for things (put together here from pieces, so this file passes its own check)
THEIR_WORDS = ["live" + "2d", "cub" + "ism", "moc" + "3", "art" + "mesh", "param" + "angle", "param" + "eye",
               "param" + "mouth", "key" + "form", "ino" + "chi"]
MAY_NAME_THEM = ("README.md", "PROVENANCE.md")              # only to say what KaliburOfKuda is not made from
TAKEN = ["adapted " + "from", "ported " + "from", "GNU General " + "Public License",
         "All rights " + "reserved", "SPDX-" + "License", "stack" + "overflow.com", "gist." + "github"]
PRIVATE = [r"[A-Za-z]:[\\/]+Users[\\/]+(?![\\/]|you[\\/])", "/home/" + "claude", "/mnt/" + "user-data"]
MODEL_LIBRARIES = {"torch", "torchvision", "diffusers", "transformers", "accelerate", "safetensors", "huggingface_hub",
                   "PIL"}


def shared():
    """Every file that would be shared: all but what is the person's own."""
    found = []
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if path.is_file() and not any(part in KEPT_OUT for part in relative.parts) and path.suffix != ".pyc":
            found.append(relative)
    return found


def text_of(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


def texts():
    """(file, its text) for every shared file that is text (what is not is another check's to report)."""
    for relative in shared():
        if relative.suffix.lower() in TEXT:
            yield relative, (ROOT / relative).read_text(encoding="utf-8", errors="replace")

MOVING = Path("docs/makiyama.gif")      # the one moving picture: the default character, shown in the README


def in_default(relative):
    return len(relative.parts) == 3 and relative.parts[0] == "default"


class CleanRoom(unittest.TestCase):
    def test_every_code_file_says_whose_it_is(self):
        for relative in shared():
            if relative.suffix == ".py":
                first = text_of(relative).split("\n", 1)[0]
                self.assertEqual(first, HEADER, f"{relative} must begin with the header line")
            elif relative.suffix == ".bat":
                lines = (ROOT / relative).read_bytes().decode("ascii").split("\r\n")
                self.assertEqual(lines[0], "@echo off", relative)
                self.assertEqual(lines[1], "rem " + HEADER[2:], relative)

    def test_only_text_is_shared_but_for_the_default_characters_pictures(self):
        for relative in shared():
            if in_default(relative) and relative.name in ("sheet.png", "preview.png"):
                continue
            if relative == MOVING:
                continue
            self.assertIn(relative.suffix.lower(), TEXT, f"{relative}: only text files are shared (no art, no "
                                                         "models, no programs)")
            try:
                text_of(relative)
            except UnicodeDecodeError:
                self.fail(f"{relative} is not a text file")

    def test_the_one_moving_picture_is_the_default_character_and_says_so(self):
        """Asked for by the owner (2026-12-04): a clip of the default character on the project's page. It is a
        plain GIF with no notes inside it, small enough for a page, and the README says who she is and that
        her art is AI-generated, where it shows her."""
        if not (ROOT / MOVING).is_file():
            return                                          # a copy without her
        raw = (ROOT / MOVING).read_bytes()
        self.assertIn(raw[:6], (b"GIF89a", b"GIF87a"))
        self.assertLess(len(raw), 5_000_000, "small enough to open with the page")
        self.assertNotIn(b"\x21\xfe", raw[:800], "no comment block at its head")
        for word in (b"XMP", b"xmp", b"Users", b"http"):
            self.assertNotIn(word, raw, f"{word!r} inside the moving picture")
        readme = text_of(Path("README.md"))
        at = readme.index("](docs/makiyama.gif)")
        near = readme[at - 300:at + 500]
        self.assertIn("Makiyama", near)
        self.assertIn("AI-generated", near)
        self.assertIn("CREDITS.txt", near)

    def test_a_default_character_carries_her_credit(self):
        folder = ROOT / "default"
        if not folder.is_dir():
            return                                          # none is shared yet
        characters = [p for p in folder.iterdir() if p.is_dir()]
        self.assertLessEqual(len(characters), 1, "one default character, no more")
        for character in characters:
            self.assertEqual({p.name for p in character.iterdir()}, {"rig.json", "sheet.png", "preview.png", "CREDITS.txt"})
            credits = (character / "CREDITS.txt").read_text(encoding="utf-8")
            self.assertRegex(credits, r"AI-generated character art|Character art by ", "her art's credit is with her")

    def test_none_of_another_avatar_programs_words_are_here(self):
        theirs = re.compile("|".join(THEIR_WORDS), re.IGNORECASE)
        for relative, text in texts():
            if relative == Path("tests/test_clean_room.py"):
                continue
            if relative.suffix == ".md" and relative.as_posix() in MAY_NAME_THEM:
                text = re.sub("Live" + "2D( Cub" + "ism)?|Ino" + "chi2D", "", text)     # named, never used
            found = theirs.search(text)
            self.assertIsNone(found, f"{relative} has \"{found.group(0) if found else ''}\"")

    def test_nothing_says_it_was_taken_from_somewhere(self):
        taken = re.compile("|".join(re.escape(words) for words in TAKEN), re.IGNORECASE)
        for relative, text in texts():
            found = taken.search(text)
            self.assertIsNone(found, f"{relative} has \"{found.group(0) if found else ''}\"")
            if relative.name != "LICENSE":
                self.assertNotRegex(text, r"Copyright \(c\)", f"{relative}: the copyright line lives in LICENSE")

    def test_nothing_private_is_shared(self):
        private = re.compile("|".join(PRIVATE))
        for relative, text in texts():
            found = private.search(text)
            self.assertIsNone(found, f"{relative} has a path from someone's computer: "
                                     f"\"{found.group(0) if found else ''}\"")
        ignored = text_of(Path(".gitignore")).split()
        for folder in ("data/", "logs/", "rigs/", "jobs/", "models/", "python/", "BaseArt/", "__pycache__/"):
            self.assertIn(folder, ignored, f".gitignore must keep {folder} out")

    def test_the_licence_is_mit(self):
        licence = text_of(Path("LICENSE"))
        self.assertTrue(licence.startswith("MIT License"))
        self.assertIn("Permission is hereby granted, free of charge", licence)

    def test_provenance_accounts_for_every_shared_file_and_no_other(self):
        provenance = text_of(Path("PROVENANCE.md"))
        listed = set(re.findall(r"^\| `([^`]+)` \|", provenance, re.MULTILINE))
        here = {relative.as_posix() for relative in shared() if not in_default(relative)}
        self.assertEqual(sorted(here - listed), [], "shared files PROVENANCE.md does not list")
        self.assertEqual(sorted(listed - here), [], "files PROVENANCE.md lists that are not here")

    def test_the_programs_never_load_the_model_libraries(self):
        for relative in shared():
            if relative.suffix != ".py" or relative == Path("workers/paint_worker.py"):
                continue
            tree = ast.parse(text_of(relative))
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    names = [node.module or ""]
                for name in names:
                    self.assertNotIn(name.split(".")[0], MODEL_LIBRARIES,
                                     f"{relative} loads {name}: only the painting helper may")

    def test_the_build_log_knows_this_version(self):
        from kalibur2d import __version__
        self.assertIn(f"## {__version__}", text_of(Path("docs/BUILD_LOG.md")))
        self.assertIn(__version__, text_of(Path("README.md")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
