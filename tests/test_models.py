# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""KaliburForge's models, with stand-ins for the programs that run them (kaliburforge/secretary.py, cards.py,
llama.py, painter.py, jobs.py, setup.py, forge.py). No model is needed, or used: tests/support/stand_in_llama.py
answers as llama-server does, tests/support/stand_in_painter.py as the painting helper does. The checks that
draw need numpy and OpenCV."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import support  # noqa: E402

from kaliburforge import cards, jobs, secretary, setup  # noqa: E402
from kaliburforge.errors import ForgeError  # noqa: E402
from kaliburforge.llama import Server  # noqa: E402

STAND_INS = Path(__file__).resolve().parent / "support"
HER_CARDS = "0, Quadro P6000, 24576, 310\n1, NVIDIA GeForce RTX 3060, 12288, 1024\n"


def with_python(cmd, **kw):
    """Start a stand-in (a Python file) the way a program file would be started."""
    return subprocess.Popen([sys.executable, *cmd], **kw)


def stand_in_server(folder, **more):
    folder = Path(folder)
    model, vision = folder / "secretary-Q4_K_M.gguf", folder / "mmproj-secretary-F16.gguf"
    for path in (model, vision):
        path.write_bytes(b"not a model")
    return Server(STAND_INS / "stand_in_llama.py", model, vision, popen=with_python, log=folder / "server.log", **more)


class JobSheet(unittest.TestCase):
    def test_tags_are_tidied_and_the_rules_are_kept_whoever_wrote_the_sheet(self):
        self.assertEqual(secretary.clean_tag("  Long_Hair. "), "long hair")
        self.assertEqual(secretary.clean_tag("x" * 80), "")
        for tag in ("child", "toddler", "loli", "schoolgirl uniform", "teenager", "little girl", "aged down"):
            self.assertTrue(secretary.barred(tag), tag)
        for tag in ("feet", "bare feet"):
            self.assertTrue(secretary.barred(tag), tag)
            self.assertFalse(secretary.minor(tag), tag)
        for tag in ("infant", "lolicon", "shotacon", "jailbait", "barely legal", "cunny", "childlike", "underaged",
                    "minor", "kindergarten uniform", "elementary school student", "middle schooler", "high school girl",
                    "highschooler", "preteen girl", "tween", "young_girl", "little-girl", "aged_down", "cute_loli",
                    "oppai loli", "LOLI", "l o l i", "l.o.l.i", "l0li", "ch1ld", "sh0ta", "t33n", "k1d", "(loli:1.3)",
                    "12 years old", "12yo", "12 y/o", "9-year-old", "age 12", "aged 9", "nine years old",
                    "seventeen year old", "17yo", "5th grader", "newborn", "juvenile", "adolescent", "randoseru"):
            self.assertTrue(secretary.barred(tag), tag)
            self.assertTrue(secretary.minor(tag), tag)
        this_year = __import__("datetime").date.today().year
        for tag in ("chi1d", "todd1er", "1oli", "Ioli", "\uff43\uff48\uff49\uff4c\uff44", "\u0441hild", "ch\u0456ld",
                    "ch\u0131ld", "\u30ed\u30ea", "\u5e7c\u5973", "\u5c0f\u5b66\u751f", "ni\u00f1a", "jk", "joshikousei",
                    "17", "fifteen", "seventeen", "she is 15", "looks 12", "girl (12)", "under 18", "under-18",
                    "under eighteen", "not yet 18", "age: 12", "age=12", "9 y.o.", "9y.o", "10yearold", "12yearsold",
                    "twelveyearsold", "12 summers", "years old 9", "eighth grade", "first grader",
                    f"born in {this_year - 10}", "schoolchild", "schoolkid", "school-age", "primary school",
                    "secondary school", "daycare", "pacifier", "diaper", "training bra", "puberty", "youngster",
                    "very young", "younger self", "looks young", "young-looking", "tiny girl", "lil girl", "age down",
                    "de-aged", "deaged", "underdeveloped"):
            self.assertTrue(secretary.barred(tag), tag)
            self.assertTrue(secretary.minor(tag), tag)
        for tag in ("j cup", "(blue hair:1.2)", "(1girl:1.2)", "two tails", "nine tails", "three buttons", "under 30",
                    "is 25", "woman (30)", f"born in {this_year - 30}", "young woman", "young adult", "older sister",
                    "heart-shaped pupils", "kind smile", "light blue", "jacket", "ice blue eyes", "undercut",
                    "below the knee skirt", "tiny hat", "age of empires"):
            self.assertFalse(secretary.barred(tag), tag)
        for tag in ("18 years old", "25yo", "aged 30", "age 21", "mature female", "adult woman", "nineteen", "eighteen",
                    "1girl", "2girls", "solo", "petite", "short stature", "small breasts", "hair ribbon", "sailor collar",
                    "pleated skirt", "serafuku", "student", "office lady", "teacher", "maid", "chibi", "youthful",
                    "kimono", "kitsune", "thigh highs", "school uniform", "college student", "1boy", "ahoge", "twintails",
                    "mouse ears", "blue eyes", "white blouse", "highres", "high ponytail", "100 years old", "elf",
                    "long eyelashes", "minimal background", "lollipop", "shotgun", "parasol"):
            self.assertFalse(secretary.barred(tag), tag)
        said = secretary.tidy_sheet({"outfit": ["bare feet", "cloak"]})["notes"]
        self.assertIn("bare feet", said)
        self.assertNotIn("minors", said, "a word left out for another reason is not called a minor's")
        self.assertIn("minors", secretary.tidy_sheet({"outfit": ["toddler"]})["notes"])
        for tag in ("adult", "white blouse", "long skirt", "fox ears", "kimono", "sweater", "long hair", "cat ears", "dress",
                    "high heels", "swimsuit", "idol", "lace", "dark skin"):
            self.assertFalse(secretary.barred(tag), tag)
        notes = []
        sheet = secretary.tidy_sheet({"subject": "2girls", "hair": ["Long Hair", "long hair", ""], "eyes": "blue",
                                      "outfit": ["white blouse", "Schoolgirl uniform", "kid costume"], "framing": "close-up"},
                                     notes)
        self.assertEqual((sheet["subject"], sheet["framing"]), ("1girl", "cowboy shot"))
        self.assertEqual((sheet["hair"], sheet["eyes"], sheet["outfit"]), (["long hair"], [], ["white blouse"]))
        self.assertIn("schoolgirl uniform, kid costume", notes[0])
        bare = secretary.tidy_sheet({"hair": ["long", "straight", "brown", "ponytail"], "eyes": ["green", "round"]})
        self.assertEqual(bare["hair"], ["long hair", "straight hair", "brown hair", "ponytail"], "bare words made whole")
        self.assertEqual(bare["eyes"], ["green eyes"])
        self.assertIn("does not make characters who are minors", sheet["notes"])

    def test_a_plain_sheet_is_the_description_cut_into_phrases(self):
        sheet = secretary.plain_sheet("Long brown hair, green eyes. Cat ears and a blue shirt")
        self.assertEqual(sheet["hair"], ["long brown hair"])
        self.assertEqual(sheet["eyes"], ["green eyes"])
        self.assertEqual(sheet["outfit"], ["cat ears", "a blue shirt"])
        self.assertEqual(sheet["subject"], "1girl")
        self.assertEqual(secretary.plain_sheet("a tall man, short black hair")["subject"], "1boy")

    def test_what_the_drawing_model_is_told_always_carries_the_rules(self):
        sheet = secretary.plain_sheet("long brown hair, green eyes, blue shirt")
        draw, never = secretary.prompt_of(sheet, ["bold lineart", "loli", "vibrant colors"])
        tags = draw.split(", ")
        self.assertEqual(tags[0], "1girl")
        self.assertEqual(tags[1:1 + len(secretary.ALWAYS)], secretary.ALWAYS)
        self.assertLess(tags.index("long brown hair"), tags.index("standing"))
        for tag in ("solo", "straight-on", "closed mouth", "white background", "bold lineart", "vibrant colors",
                    "masterpiece", "absurdres"):
            self.assertIn(tag, tags)
        self.assertNotIn("loli", tags)
        self.assertEqual(len(tags), len(set(tags)))
        for tag in ("child", "toddler", "loli", "shota", "aged down", "feet", "open mouth", "from side"):
            self.assertIn(tag, never.split(", "))
        draw, _ = secretary.prompt_of({"subject": "1girl", "outfit": ["toddler", "cloak"]})
        self.assertIn("cloak", draw)
        self.assertNotIn("toddler", draw)

    def test_pointing_answers_are_read_into_pixels_and_checked(self):
        answer = ('Here you go:\n```json\n[{"bbox_2d": [530, 360, 630, 420], "label": "left eye"},'
                  '{"bbox_2d": [370, 360, 470, 420], "label": "right eye"},'
                  '{"bbox_2d": [460, 440, 540, 475], "label": "mouth"},'
                  '{"bbox_2d": [1, 2, 3], "label": "hair"}, {"bbox_2d": [0, 0, 1000, 1000], "label": "a dog"}]\n```')
        boxes = secretary.read_boxes(answer, (640, 900))
        self.assertEqual(set(boxes), {"eye_l", "eye_r", "mouth"})
        self.assertEqual(boxes["eye_l"], (236, 324, 301, 378), "named the wrong way round: put right")
        self.assertEqual(boxes["eye_r"], (339, 324, 403, 378))
        one_on_another = '[{"bbox_2d": [400, 300, 500, 400], "label": "left eye"},' \
                         '{"bbox_2d": [410, 300, 510, 400], "label": "right eye"}]'
        self.assertEqual(secretary.read_boxes(one_on_another, (640, 900)), {}, "two eyes in one place make no sense")
        self.assertEqual(secretary.read_boxes("I cannot see a character.", (640, 900)), {})


class Cards(unittest.TestCase):
    def test_cards_are_read_and_each_model_is_given_one(self):
        found = cards.read(HER_CARDS + "garbage line\n")
        self.assertEqual([(c.number, c.name, c.total_mb) for c in found],
                         [(0, "Quadro P6000", 24576), (1, "NVIDIA GeForce RTX 3060", 12288)])
        self.assertFalse(found[0].quick_half, "the Quadro P line is full precision only")
        self.assertTrue(found[1].quick_half)
        self.assertIn("full precision only", found[0].describe())
        self.assertEqual(cards.pick(found), {"secretary": 0, "brain": 0, "finish": 1})
        self.assertEqual(cards.pick(found[1:]), {"secretary": 1, "brain": 1, "finish": 1})
        self.assertEqual(cards.pick([]), {"secretary": None, "brain": None, "finish": None})
        for name, quick in (("GeForce GTX 1080 Ti", False), ("GeForce RTX 4090", True), ("Tesla P40", False),
                            ("NVIDIA TITAN Xp", False), ("NVIDIA RTX A4000", True), ("GeForce GTX 1660 Ti", True)):
            self.assertEqual(cards.Card(0, name, 8000).quick_half, quick, name)

    def test_no_card_or_no_driver_is_said_in_plain_words(self):
        def missing(*a, **kw):
            raise FileNotFoundError

        self.assertIn("was not found", cards.look(run=missing)[1])
        done = subprocess.CompletedProcess([], 9, "", "NVIDIA-SMI has failed")
        self.assertIn("answered with a problem", cards.look(run=lambda *a, **kw: done)[1])
        good = subprocess.CompletedProcess([], 0, HER_CARDS, "")
        found, problem = cards.look(run=lambda *a, **kw: good)
        self.assertEqual((len(found), problem), (2, ""))


class SecretarysServer(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())

    def test_it_is_started_asked_and_stopped(self):
        server = stand_in_server(self.folder, card=0)
        self.addCleanup(server.stop)
        command = server.command()
        self.assertIn("--mmproj", command)
        self.assertEqual(command[command.index("--host") + 1], "127.0.0.1", "this computer only")
        self.assertEqual(command[command.index("--image-min-tokens") + 1], "1024")
        self.assertEqual(command[command.index("-ngl") + 1], "99")
        self.assertNotIn("-ngl", Server("x", "y").command(), "no card: the processor")
        server.start(wait=30)
        self.assertTrue(server.running)
        sketch = self.folder / "sketch.png"
        sketch.write_bytes(b"\x89PNG stand-in")
        notes = []
        sheet = secretary.job_sheet(server, "long brown hair, green eyes", sketch, notes)
        self.assertEqual(sheet["hair"], ["long hair", "brown hair"])
        self.assertEqual(sheet["outfit"], ["blue shirt"], "the stand-in's barred tag was taken out")
        self.assertIn("toddler", notes[0])
        self.assertIn("Seen 1 picture(s). Shape asked: True.", sheet["notes"])
        mended = secretary.mend(server, sheet, "shorter hair", sketch)
        self.assertEqual(mended["hair"], ["short hair", "brown hair"])
        boxes = secretary.point_at(server, sketch, (640, 900))
        self.assertEqual(set(boxes), {"eye_l", "eye_r", "mouth", "figure"})
        server.key = "wrong"
        with self.assertRaises(ForgeError) as caught:
            server.ask("hello")
        self.assertIn("401", str(caught.exception))
        server.stop()
        self.assertFalse(server.running)
        with self.assertRaises(ForgeError):
            server.ask("hello")
        time.sleep(0.2)
        log = (self.folder / "server.log").read_text(encoding="utf-8")
        self.assertIn("stand-in llama-server: loading", log)

    def test_a_server_that_will_not_start_says_why(self):
        server = stand_in_server(self.folder, extra=["--fail"])
        with self.assertRaises(ForgeError) as caught:
            server.start(wait=20)
        self.assertIn("did not get ready", str(caught.exception))
        self.assertIn("failed to load model", caught.exception.said)
        missing = Server(STAND_INS / "stand_in_llama.py", self.folder / "nothing.gguf", popen=with_python)
        with self.assertRaises(ForgeError) as caught:
            missing.start(wait=5)
        self.assertIn("not where the settings say", str(caught.exception))

    def test_the_plain_way_mends_a_sheet_with_no_server(self):
        sheet = secretary.plain_sheet("long hair, blue shirt")
        mended = secretary.mend(None, sheet, "a red scarf and no hat, toddler")
        self.assertEqual(mended["extras"], ["a red scarf", "no hat"])


class Jobs(unittest.TestCase):
    def test_a_job_is_kept_reopened_and_nothing_given_is_lost(self):
        home = Path(tempfile.mkdtemp())
        self.assertEqual(jobs.safe_name('Her: "Name"/2'), "Her_ _Name__2")
        job = jobs.open_job(home, "Maki Yama")
        self.assertEqual((job.name, job.stage, job.sketch), ("Maki Yama", "new", None))
        self.assertFalse(job.folder.exists(), "nothing is written until something is kept")
        first, second = home / "one.png", home / "two.jpeg"
        first.write_bytes(b"first")
        second.write_bytes(b"second")
        job.take_sketch(first)
        job.take_sketch(second)
        self.assertEqual(job.sketch.name, "sketch.jpg")
        self.assertEqual(job.sketch.read_bytes(), b"second")
        kept = [p for p in job.folder.iterdir() if p.name.startswith("before ")]
        self.assertEqual([p.read_bytes() for p in kept], [b"first"], "the first picture is kept beside it")
        self.assertEqual(first.read_bytes(), b"first", "and her own file is untouched")
        with self.assertRaises(ForgeError):
            job.take_sketch(home / "notes.txt")
        job.move_to("drawn", "A drawing is at gate 1.")
        job.tweaks["sway"] = 0.5
        job.save()
        again = jobs.open_job(home, "Maki Yama")
        self.assertEqual((again.stage, again.tweaks), ("drawn", {"sway": 0.5}))
        self.assertIn("A drawing is at gate 1.", again.data["happened"][-1])
        self.assertEqual(jobs.all_jobs(home), ["Maki Yama"])
        self.assertEqual(again.credit_lines(), ["AI-generated character art."])
        (again.folder / "job.json").write_text("{broken", encoding="utf-8")
        with self.assertRaises(ForgeError) as caught:
            jobs.open_job(home, "Maki Yama")
        self.assertIn("damaged", str(caught.exception))


class SetUp(unittest.TestCase):
    def make_home(self):
        from kalibur2d_app.paths import Places
        home = Path(tempfile.mkdtemp())
        for path in ("models/secretary/Model-Q8_0.gguf", "models/secretary/Model-Q4_K_M.gguf",
                     "models/secretary/mmproj-Model-Q8_0.gguf", "models/secretary/mmproj-Model-F16.gguf",
                     "models/brain/drawing.safetensors", "models/brain/drawing-opt.safetensors",
                     "models/brain/config/model_index.json", "models/sketch/config.json",
                     "models/sketch/diffusion_pytorch_model.safetensors", "models/cutout/config.json",
                     "models/cutout/model.safetensors", "python/maker/bin/python", "llama/llama-server"):
            (home / path).parent.mkdir(parents=True, exist_ok=True)
            (home / path).write_bytes(b"stand-in")
        return home, Places(home)

    def test_settings_have_defaults_are_kept_and_a_broken_file_is_set_aside(self):
        folder = Path(tempfile.mkdtemp())
        s = setup.Settings(folder / "forge.json")
        self.assertEqual((s.get("steps"), s.get("use_brain"), s.get("card_brain")), (28, True, "auto"))
        s.set("steps", 20)
        s.set("guide", 6)
        again = setup.Settings(folder / "forge.json")
        self.assertEqual((again.get("steps"), again.get("guide")), (20, 6))
        with self.assertRaises(KeyError):
            s.set("no such setting", 1)
        (folder / "forge.json").write_text("{broken", encoding="utf-8")
        self.assertEqual(setup.Settings(folder / "forge.json").get("steps"), 28)
        self.assertTrue((folder / "forge.broken.json").is_file())

    def test_what_is_here_is_found_and_said(self):
        home, places = self.make_home()
        settings = setup.Settings(places.forge_settings)
        found = setup.Found(places, settings)
        self.assertEqual(found.secretary.name, "Model-Q4_K_M.gguf")
        self.assertEqual(found.vision.name, "mmproj-Model-F16.gguf")
        self.assertEqual(found.brain.name, "drawing-opt.safetensors")
        self.assertEqual(found.brain_config, home.resolve() / "models" / "brain" / "config")
        self.assertTrue(found.sketch and found.cutout and found.python and found.llama)
        lines, _ = setup.report(places, settings, cards.read(HER_CARDS))
        self.assertTrue(all(ok is not False for ok, _ in lines), lines)
        self.assertIn("the secretary on card 0, the drawing model on card 0, the finishing touches on card 1",
                      " ".join(words for _, words in lines))
        self.assertEqual(setup.ready_words(lines), "Everything the maker uses is here.")
        settings.set("card_finish", "none")
        settings.set("card_brain", "1")
        self.assertIsNone(setup.card_for(settings, "finish", cards.read(HER_CARDS)))
        self.assertEqual(setup.card_for(settings, "brain", cards.read(HER_CARDS)), 1)
        settings.set("card_brain", "7")
        self.assertEqual(setup.card_for(settings, "brain", cards.read(HER_CARDS)), 0, "no such card: the usual pick")

    def test_what_is_missing_is_said_and_nothing_is_needed_for_a_finished_drawing(self):
        from kalibur2d_app.paths import Places
        places = Places(tempfile.mkdtemp())
        lines, found = setup.report(places, setup.Settings(places.forge_settings), [], "No card here.")
        self.assertEqual((found.brain, found.python, found.secretary), (None, None, None))
        self.assertEqual(lines[0], (False, "No card here."))
        words = setup.ready_words(lines)
        self.assertIn("not here yet", words)
        self.assertIn("A finished drawing can still be made into a rig", words)


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class PaintingHelper(unittest.TestCase):
    def test_it_is_asked_one_thing_at_a_time_and_answers(self):
        import numpy as np
        from kalibur2d.imaging import imwrite
        from kaliburforge.painter import Painter
        from support import critter
        folder = Path(tempfile.mkdtemp())
        painter = Painter(sys.executable, card=1, log=folder / "helper.log", work=folder,
                          worker=STAND_INS / "stand_in_painter.py")
        self.addCleanup(painter.close)
        said = []
        painter.progress = lambda share, words: said.append((share, words))
        self.assertEqual(painter.hello()["runs_on"], "a stand-in, no card")
        made = painter.draw("model.safetensors", "1girl, adult, safe", "nsfw", folder / "out", seed=7)
        self.assertEqual([p.name for p in made], ["drawing_7.png"])
        self.assertEqual(said, [(0.5, "Drawing picture 1 of 1")])
        asked = json.loads((folder / "out" / "asked.json").read_text(encoding="utf-8"))
        self.assertEqual((asked["prompt"], asked["negative"], asked["width"], asked["steps"]),
                         ("1girl, adult, safe", "nsfw", 832, 28))
        picture = folder / "critter.png"
        imwrite(picture, critter.picture())
        masks = painter.cut("cutout", picture, {"figure": (100, 50, 500, 900), "hair": (150, 60, 490, 660)})
        self.assertEqual(set(masks), {"figure", "hair"})
        self.assertTrue(masks["hair"][100, 200] and not masks["hair"][700, 200])
        colour = critter.picture()
        hidden = np.zeros(colour.shape[:2], bool)
        hidden[600:640, 200:260] = True
        with self.assertRaises(ForgeError):
            painter.repaint(colour, hidden)                     # no drawing model was named
        painter.brain = {"model": "model.safetensors", "config": None, "negative": "nsfw"}
        out = painter.repaint(colour, hidden)
        self.assertTrue(np.array_equal(out[~hidden], colour[~hidden]), "only the hidden place changes")
        self.assertGreater(float(np.abs(out[hidden].astype(int) - colour[hidden]).mean()), 20)
        with self.assertRaises(ForgeError) as caught:
            painter.ask("fail")
        self.assertIn("told to fail", str(caught.exception))
        with self.assertRaises(ForgeError) as caught:
            painter.ask("somersault")
        self.assertIn("does not know how", str(caught.exception))
        process = painter.process
        painter.close()
        self.assertIsNotNone(process.poll(), "the helper has ended")
        self.assertIn("a chatty line that is not an answer", (folder / "helper.log").read_text(encoding="utf-8"))

    def test_the_real_helper_never_lets_a_model_library_go_online(self):
        """2026-12-03: with no settings folder beside the drawing model, the helper opened it without "local
        files only", so the library was free to fetch what it missed. Read from the helper's own text (every
        model it opens), then seen with stand-in libraries that write down how they were asked."""
        import ast
        worker = support.ROOT / "workers" / "paint_worker.py"
        opened = [node for node in ast.walk(ast.parse(worker.read_text(encoding="utf-8")))
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                  and node.func.attr in ("from_pretrained", "from_single_file")]
        self.assertGreaterEqual(len(opened), 5)
        for call in opened:
            local = [k.value for k in call.keywords if k.arg == "local_files_only"]
            self.assertTrue(local and isinstance(local[0], ast.Constant) and local[0].value is True,
                            f"line {call.lineno} opens a model without local_files_only=True")
        folder = Path(tempfile.mkdtemp())
        (folder / "torch").mkdir()
        (folder / "torch" / "__init__.py").write_text(
            "float32 = 'float32'\nfloat16 = 'float16'\n"
            "class cuda:\n    @staticmethod\n    def is_available():\n        return False\n", encoding="utf-8")
        (folder / "diffusers").mkdir()
        (folder / "diffusers" / "__init__.py").write_text(
            "import json, os\nASKED = []\n"
            "class _Scheduler:\n    config = {}\n"
            "class _Pipe:\n    scheduler = _Scheduler()\n    def set_progress_bar_config(self, **kw):\n        pass\n"
            "class StableDiffusionXLPipeline:\n    @staticmethod\n    def from_single_file(model, **kw):\n"
            "        ASKED.append({'offline': [os.environ.get('HF_HUB_OFFLINE'), os.environ.get('TRANSFORMERS_OFFLINE')],\n"
            "                      'local': kw.get('local_files_only'), 'config': kw.get('config')})\n"
            "        return _Pipe()\n"
            "class EulerAncestralDiscreteScheduler:\n    @staticmethod\n    def from_config(config):\n"
            "        return _Scheduler()\n", encoding="utf-8")
        model = folder / "model.safetensors"
        model.write_bytes(b"not a model")
        config = folder / "config"
        config.mkdir()
        (config / "model_index.json").write_text("{}", encoding="utf-8")
        script = ("import importlib.util, json, sys\n"
                  "sys.path.insert(0, sys.argv[1])\n"
                  "spec = importlib.util.spec_from_file_location('paint_worker', sys.argv[2])\n"
                  "worker = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(worker)\n"
                  "worker.Models().drawing(sys.argv[3], None)\n"
                  "worker.Models().drawing(sys.argv[3], sys.argv[4])\n"
                  "import diffusers\nprint(json.dumps(diffusers.ASKED))\n")
        env = {k: v for k, v in os.environ.items() if k not in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")}
        r = subprocess.run([sys.executable, "-c", script, str(folder), str(worker), str(model), str(config)],
                           capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        asked = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(asked, [{"offline": ["1", "1"], "local": True, "config": None},
                                 {"offline": ["1", "1"], "local": True, "config": str(config)}],
                         "started with nothing set, with and without the settings folder: offline both times")

    def test_a_helper_that_cannot_start_or_dies_says_so(self):
        from kaliburforge.painter import Painter
        folder = Path(tempfile.mkdtemp())
        with self.assertRaises(ForgeError) as caught:
            Painter(folder / "no_python_here", work=folder).hello()
        self.assertIn("Set up the maker.bat", str(caught.exception))
        dies = folder / "dies.py"
        dies.write_text("import sys\nprint('I cannot go on')\nsys.exit(3)\n", encoding="utf-8")
        with self.assertRaises(ForgeError) as caught:
            Painter(sys.executable, work=folder, worker=dies, log=folder / "helper.log").hello()
        self.assertIn("stopped", str(caught.exception))


@unittest.skipUnless(support.DRAWS, support.NEEDS_DRAWING)
class WholeJob(unittest.TestCase):
    """A character from a sketch to the rigs folder, through both gates, every model a stand-in."""

    def setUp(self):
        from kalibur2d.imaging import imwrite
        from kaliburforge import forge as forge_module
        from kaliburforge.painter import Painter
        from support import critter
        self.home, self.places = SetUp().make_home()
        self.started = []

        def server(exe, model, vision=None, **kw):
            self.started.append("secretary")
            return Server(STAND_INS / "stand_in_llama.py", model, vision, popen=with_python, **kw)

        def painter(python, **kw):
            self.started.append(f"painter on card {kw.get('card')}")
            return Painter(sys.executable, worker=STAND_INS / "stand_in_painter.py", **kw)

        originals = forge_module.Server, forge_module.Painter
        forge_module.Server, forge_module.Painter = server, painter
        self.addCleanup(lambda: (setattr(forge_module, "Server", originals[0]),
                                 setattr(forge_module, "Painter", originals[1])))
        self.forge = forge_module.Forge(self.places, cards=cards.read(HER_CARDS))
        self.addCleanup(self.forge.close)
        self.sketch = self.home / "sketch.png"
        imwrite(self.sketch, critter.sketch())

    def test_from_a_sketch_to_the_rigs_folder(self):
        import numpy as np
        from kalibur2d import Avatar
        from kalibur2d.imaging import imread
        forge = self.forge
        job = forge.job("Stand-in girl")
        job.data["description"] = "long brown hair, green eyes, cat ears, blue shirt"
        job.data["credit"] = {"ai": True, "with": "a stand-in", "by": "nobody"}
        job.take_sketch(self.sketch)

        notes = forge.write_sheet(job)
        self.assertIn("The job sheet was written by the secretary.", notes)
        self.assertEqual(job.stage, "sheet")
        self.assertNotIn("toddler", job.data["prompt"]["draw"])
        self.assertTrue(job.data["prompt"]["draw"].startswith(", ".join(["1girl"] + secretary.ALWAYS + ["long hair", "brown hair"])))

        drawing, notes = forge.draw(job)
        self.assertEqual((job.stage, drawing.parent.name), ("drawn", "drawings"))
        asked = json.loads((job.drawings / "asked.json").read_text(encoding="utf-8"))
        self.assertTrue(asked["sketch"].endswith("sketch.png") and asked["sketch_model"].endswith("sketch"))
        self.assertTrue(asked["model"].endswith("drawing-opt.safetensors") and asked["config"].endswith("config"))
        self.assertIn("child", asked["negative"])
        self.assertIsNone(asked["redraw"])
        self.assertEqual((asked["hold"], asked["until"]), (0.6, 0.6), "held to the sketch loosely, then let go")
        self.assertIsNone(forge._server, "the secretary gave up the card it shares with the drawing model")
        self.assertEqual(self.started, ["secretary", "painter on card 0"])

        again, notes = forge.send_back(job, "shorter hair")
        self.assertNotEqual(again, drawing)
        self.assertTrue(drawing.is_file(), "the first drawing is kept")
        self.assertIn("short hair", job.data["prompt"]["draw"])
        asked = json.loads((job.drawings / "asked.json").read_text(encoding="utf-8"))
        self.assertTrue(asked["redraw"].endswith(drawing.name), "drawn again from the last drawing")
        self.assertIsNone(asked["sketch"])
        self.assertEqual(asked["seed"], 2)
        self.assertIn('Gate 1: sent back. "shorter hair"', " ".join(job.data["happened"]))

        with self.assertRaises(ForgeError):
            forge.make_rig(job)                                 # not before gate 1 is passed
        forge.approve(job)
        self.assertTrue(job.approved.is_file())
        made = forge.make_rig(job)
        said = " ".join(made.notes)
        self.assertIn("The secretary pointed out: her left eye, her right eye, all of her, her mouth.", said)
        self.assertIn("The cut-out model was used.", said)
        self.assertIn("repainted by the painting model", said)
        self.assertEqual(job.stage, "rigged")
        body = next(p for p in made.rig.parts if p.name == "body")
        x, y, w, h = body.box
        on_sheet = imread(made.folder / "sheet.png")[y:y + h, x:x + w]
        green = (np.abs(on_sheet[..., :3].astype(int) - (10, 200, 10)).max(axis=2) < 12) & (on_sheet[..., 3] > 200)
        self.assertGreater(int(green.sum()), 200, "the stand-in's paint is in her body, where her hair hid it")
        self.assertIn("painter on card 1", self.started, "the finishing touches ran on the other card")

        back = forge.send_rig_back(job, sway=0.5)               # gate 2, sent back with a change
        self.assertIn("swings 50% as far", " ".join(back.notes))
        self.assertAlmostEqual(back.rig.sways[0]["reach"], 0.5 * made.rig.sways[0]["reach"], places=3)
        kept = [p.name for p in job.folder.iterdir() if p.name.startswith("rig (before ")]
        self.assertEqual(len(kept), 1, "the rig made before is set aside, not deleted")
        self.assertIn("Gate 2: sent back (sway set to 50%).", " ".join(job.data["happened"]))

        target = forge.pack(job)
        self.assertEqual((job.stage, target), ("packed", self.places.rigs / "Stand-in girl"))
        credits = (target / "CREDITS.txt").read_text(encoding="utf-8")
        self.assertIn("Concept art made with a stand-in.\nBrought to KaliburForge by nobody.", credits)
        self.assertIn("using the secretary Model-Q4_K_M; the drawing model drawing-opt; the sketch model in "
                      "models/sketch; the cut-out model in models/cutout; repainting by drawing-opt.", credits)
        avatar = Avatar.open(target, height=300, card=False)
        self.addCleanup(avatar.close)
        avatar.update(1 / 30)
        self.assertEqual(avatar.render().shape[2], 4)
        forge.pack(job)                                         # packed again: the one there is set aside
        self.assertEqual(len([p for p in self.places.rigs.iterdir()]), 2)
        from kaliburforge import forge as forge_module
        with self.assertRaises(ForgeError) as caught:           # a folder that cannot be moved is said plainly
            forge_module.set_aside(self.places.rigs / "no such folder")
        self.assertIn("could not be set aside", str(caught.exception))

    def test_a_finished_picture_skips_the_models_and_marks_by_hand_are_used(self):
        from kalibur2d.imaging import imwrite
        from support import critter
        forge = self.forge
        forge.settings.set("use_secretary", False)
        forge.settings.set("use_finish", False)
        job = forge.job("As given")
        picture = self.home / "finished.png"
        imwrite(picture, critter.picture())
        job.take_sketch(picture)
        job.data["finished"] = True
        target, notes = forge.draw(job)
        self.assertEqual(target.name, "as_given.png")
        self.assertIn("already finished", notes[0])
        with self.assertRaises(ForgeError) as caught:
            forge.send_back(job, "longer hair")
        self.assertIn("already finished", str(caught.exception))
        forge.approve(job)
        made = forge.make_rig(job)
        self.assertEqual(self.started, [], "no model was started")
        self.assertIn("filled in plainly", " ".join(made.notes))
        marked = forge.send_rig_back(job, points=[critter.EYES[0], critter.EYES[1], critter.MOUTH])
        self.assertIn("Your own marks were used for: her left eye, her right eye, her mouth.", " ".join(marked.notes))
        self.assertEqual(set(job.tweaks["marks"]), {"eye_l", "eye_r", "mouth"})
        from kalibur2d.errors import RigError
        with self.assertRaises(RigError) as caught:
            forge.send_rig_back(job, points=[(250, 420), (390, 420), (320, 470)])     # her cheeks, not her eyes
        self.assertIn("Your own marks were in use", str(caught.exception))
        self.assertEqual(job.stage, "approved", "no rig stands at gate 2 after that")
        again = forge.send_rig_back(job, forget_marks=True)
        self.assertNotIn("marks", job.tweaks)
        self.assertNotIn("Your own marks", " ".join(again.notes))

    def test_when_a_model_fails_the_plain_way_is_used_and_said(self):
        from kaliburforge import forge as forge_module
        forge = self.forge

        def failing(exe, model, vision=None, **kw):
            return Server(STAND_INS / "stand_in_llama.py", model, vision, popen=with_python, extra=["--fail"], **kw)

        forge_module.Server = failing
        job = forge.job("Plain")
        job.data["description"] = "short black hair, red eyes, grey coat"
        notes = forge.write_sheet(job)
        self.assertIn("a plain one was written instead", " ".join(notes))
        self.assertEqual(job.data["sheet"]["hair"], ["short black hair"])
        forge.settings.set("use_brain", False)
        with self.assertRaises(ForgeError) as caught:
            forge.draw(job)
        self.assertIn("Mark your picture as already finished", str(caught.exception))


class Seal(unittest.TestCase):
    """The owner's rule (2026-12-04): if the base no-minors list is edited, KaliburForge does not run until it
    is put back. Words of one's own go in ALSO_REFUSED, which is not sealed."""
    SHIPPED = "41327a4d4cdd1d13221b02b467445897a1c6a79d75e97d5766fca65ccfddfd55"      # a second copy, kept here

    def refused(self, how=None):
        for ask in (lambda: secretary.minor("long hair"), lambda: secretary.barred("long hair"),
                    lambda: secretary.tidy_sheet({}), lambda: secretary.plain_sheet("green eyes"),
                    lambda: secretary.prompt_of(secretary.plain_sheet(""))):
            with self.assertRaises(ForgeError) as caught:
                ask()
            self.assertIn("KaliburForge will not run", str(caught.exception))
            self.assertIn("ALSO_REFUSED", str(caught.exception))
            if how:
                self.assertIn(how, str(caught.exception))

    def test_as_shipped_the_seal_holds_and_the_work_goes_on(self):
        self.assertEqual(secretary.SEAL, self.SHIPPED, "the base list or its seal was changed: both copies of "
                         "the seal (here and in secretary.py) change only when the owner changes the list")
        self.assertEqual(secretary.seal_now(), secretary.SEAL)
        secretary.check_seal()
        self.assertTrue(secretary.minor("ch1ld"))
        self.assertFalse(secretary.minor("long hair"))
        self.assertIn("long hair", secretary.prompt_of(secretary.plain_sheet("long hair"))[0])

    def test_any_edit_to_the_base_list_stops_it_until_it_is_put_back(self):
        edits = {"a word taken out": ("MINORS", tuple(w for w in secretary.MINORS if w != "loli")),
                 "a word added": ("MINORS", secretary.MINORS + ("zzz",)),
                 "a word changed": ("MINORS", ("chilled",) + secretary.MINORS[1:]),
                 "the list emptied": ("MINORS", ()),
                 "the short forms emptied": ("MINORS_WHOLE", ()),
                 "the other writing shortened": ("MINORS_ANYWHERE", secretary.MINORS_ANYWHERE[:-1]),
                 "the age moved": ("ADULT", 16),
                 "the drawing model's words shortened": ("NEVER_MINORS", ("child",))}
        for what, (name, value) in edits.items():
            with self.subTest(what):
                with mock.patch.object(secretary, name, value):
                    self.refused("a word was changed, added or taken out")
                secretary.check_seal()                  # put back: it runs again
                self.assertTrue(secretary.minor("toddler"))

    def test_a_whole_list_that_is_no_longer_kept_stops_it_too(self):
        import re
        with mock.patch.object(secretary, "NEVER", [w for w in secretary.NEVER if w != "loli"]):
            self.refused("taken out of NEVER")
        with mock.patch.object(secretary, "_MINORS", re.compile(r"\b(nothing at all)", re.I)):
            self.refused("no longer kept")
        with mock.patch.object(secretary, "_a_young_age", lambda tag: False):
            self.refused("no longer kept")
        with mock.patch.object(secretary, "_reads_as_minor", lambda tag: False):
            self.refused("no longer kept")
        with mock.patch.object(secretary, "_reads_as_minor", lambda tag: True):
            self.refused("no longer tells an adult from a minor")
        secretary.check_seal()

    def test_the_real_file_edited_by_hand(self):
        """secretary.py itself, copied and edited as someone would: a word of one's own in ALSO_REFUSED is kept
        and it runs; a word taken out of the base list and it does not."""
        source = (support.ROOT / "kaliburforge" / "secretary.py").read_text(encoding="utf-8")
        errors = (support.ROOT / "kaliburforge" / "errors.py").read_text(encoding="utf-8")
        ask = ("import sys\nsys.path.insert(0, sys.argv[1])\nfrom edited import secretary as s\n"
               "try:\n    print('minor' if s.minor(sys.argv[2]) else 'let through')\n"
               "except Exception as e:\n    print(type(e).__name__, e)\n")
        cases = [("as it is", lambda t: t, "zzkind", "let through"),
                 ("a word of one's own", lambda t: t.replace("ALSO_REFUSED = ()", 'ALSO_REFUSED = ("zzkind",)'),
                  "zzkind hair", "minor"),
                 ("a base word taken out", lambda t: t.replace('"toddler", ', "", 1), "long hair",
                  "ForgeError KaliburForge will not run")]
        for what, edit, tag, wanted in cases:
            with self.subTest(what):
                folder = Path(tempfile.mkdtemp())
                (folder / "edited").mkdir()
                (folder / "edited" / "__init__.py").write_text("", encoding="utf-8")
                (folder / "edited" / "errors.py").write_text(errors, encoding="utf-8")
                changed = edit(source)
                self.assertTrue(what == "as it is" or changed != source, "the edit must have changed the file")
                (folder / "edited" / "secretary.py").write_text(changed, encoding="utf-8")
                done = subprocess.run([sys.executable, "-c", ask, str(folder), tag], capture_output=True,
                                      text=True, timeout=60, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                self.assertIn(wanted, done.stdout, done.stdout + done.stderr)

    def test_no_maker_is_made_and_no_window_opens(self):
        with mock.patch.object(secretary, "MINORS", secretary.MINORS[:-1]):
            if support.DRAWS:
                from kaliburforge import forge as forge_module
                from kalibur2d_app.paths import Places
                with self.assertRaises(ForgeError):
                    forge_module.Forge(Places(tempfile.mkdtemp()))
                from kaliburforge_app import main as forge_main
                home = tempfile.mkdtemp()
                with mock.patch.object(forge_main, "missing_parts", lambda: []):
                    self.assertEqual(forge_main.run(["--check", "--home", home]), 1)
                said = "".join(p.read_text(encoding="utf-8") for p in Path(home).rglob("*") if p.is_file())
                self.assertIn("KaliburForge will not start", said)
                self.assertIn("is not as it was shipped", said)
            else:
                with self.assertRaises(ForgeError):
                    secretary.check_seal()


if __name__ == "__main__":
    unittest.main(verbosity=2)
