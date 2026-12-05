# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The painting helper: runs the drawing model and the cut-out model for KaliburForge. It is started by
kaliburforge/painter.py with the maker's Python, which has what the models need: PyTorch, diffusers and
transformers (docs/FORGE.md says how they get there, and THIRD_PARTY.md whose they are).

It reads one request a line (JSON) and answers each with one line that begins with our mark; anything else that
gets printed (the libraries are chatty) is not an answer and goes to the Forge's log.

    {"do": "hello"}                          what it runs on
    {"do": "draw", "model": ..., "prompt": ..., "negative": ..., "out": folder, "sketch": path or null,
     "sketch_model": folder, "width", "height", "steps", "guide", "seed", "hold", "until", "count", "redraw",
     "change"}
    {"do": "repaint", "model": ..., "picture": path, "mask": path, "out": path, "prompt": ..., ...}
    {"do": "cut", "model": folder, "picture": path, "boxes": {name: [x0, y0, x1, y1]}, "out": folder}
    {"do": "unload"}                         let go of the models (the card's memory is given back)
    {"do": "bye"}

The models are files on this computer; nothing is fetched. That is kept three ways: the Forge starts this helper
with the libraries told to stay offline, this file tells them so itself before any of them is loaded (for when
it is started some other way), and every model is opened with "local files only". Half precision is used when the card is quick at it (newer than NVIDIA's GTX 10 and Quadro P
lines), full precision otherwise; whichever, each model is moved onto the card only while it works, so a
24 GB card holds the drawing model at full precision and a 12 GB card holds it at half.
"""
import json
import os
import sys
import traceback
from pathlib import Path

# Told before any model library is loaded, and whoever started this helper: stay offline. (Both libraries read
# these when they are first imported, which happens further down, only when a model is asked for.)
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

MARK = "@@kalibur@@ "


def say(**answer):
    sys.stdout.write(MARK + json.dumps(answer) + "\n")
    sys.stdout.flush()


class Problem(Exception):
    """Something this helper could not do, in plain words."""


class Models:
    def __init__(self):
        self.torch = None
        self.base = None            # (key, pipeline): the drawing model as it was last loaded
        self.sketch = None          # (folder, model)
        self.cutter = None          # (folder, model, processor)

    # ---- the card
    def ready(self):
        if self.torch is None:
            try:
                import torch
            except ImportError as e:
                raise Problem("The maker's Python has no PyTorch. \"Set up the maker.bat\" installs it.") from e
            self.torch = torch
        return self.torch

    def card(self):
        """(device, kind of number, words about it)."""
        torch = self.ready()
        if not torch.cuda.is_available():
            return "cpu", torch.float32, "the processor (no graphics card PyTorch can use: this will be very slow)"
        name = torch.cuda.get_device_name(0)
        major, minor = torch.cuda.get_device_capability(0)
        quick = major >= 7                              # NVIDIA's generations before "7" are slow at half precision
        total = torch.cuda.get_device_properties(0).total_memory / 2 ** 30
        return "cuda", (torch.float16 if quick else torch.float32), (
            f"{name}, {total:.0f} GB, at {'half' if quick else 'full'} precision")

    def place(self, pipe):
        """Put a pipeline to work on the card, each of its models there only while it is used."""
        device, _, _ = self.card()
        if device == "cpu":
            return pipe
        try:
            import accelerate  # noqa: F401
            pipe.enable_model_cpu_offload()
        except ImportError:
            pipe.to(device)
        try:
            pipe.enable_vae_slicing()
        except Exception:
            pass
        return pipe

    def unload(self):
        self.base = self.sketch = self.cutter = None
        if self.torch is not None and self.torch.cuda.is_available():
            import gc
            gc.collect()
            self.torch.cuda.empty_cache()

    # ---- the drawing model
    def drawing(self, model, config):
        key = (str(model), str(config))
        if self.base is not None and self.base[0] == key:
            return self.base[1]
        self.unload()
        try:
            from diffusers import EulerAncestralDiscreteScheduler, StableDiffusionXLPipeline
        except ImportError as e:
            raise Problem("The maker's Python has no diffusers. \"Set up the maker.bat\" installs it.") from e
        if not Path(model).is_file():
            raise Problem(f"The drawing model's file is not there: {model}")
        _, kind, _ = self.card()
        try:
            if config and (Path(config) / "model_index.json").is_file():
                pipe = StableDiffusionXLPipeline.from_single_file(str(model), config=str(config),
                                                                  local_files_only=True, torch_dtype=kind)
            else:                               # no settings folder: still this computer only, never a download
                pipe = StableDiffusionXLPipeline.from_single_file(str(model), local_files_only=True,
                                                                  torch_dtype=kind)
        except Exception as e:
            raise Problem("The drawing model could not be opened. It needs its small settings files beside it "
                          "(models\\brain\\config): \"Set up the maker.bat\" fetches them. What the library "
                          f"said: {type(e).__name__}: {str(e)[:300]}") from e
        pipe.scheduler = EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
        try:
            pipe.set_progress_bar_config(disable=True)
        except Exception:
            pass
        self.base = (key, pipe)
        return pipe

    def sketch_model(self, folder):
        if self.sketch is not None and self.sketch[0] == str(folder):
            return self.sketch[1]
        from diffusers import ControlNetModel
        _, kind, _ = self.card()
        try:
            model = ControlNetModel.from_pretrained(str(folder), torch_dtype=kind, local_files_only=True)
        except Exception as e:
            raise Problem(f"The sketch model in {folder} could not be opened ({type(e).__name__}: "
                          f"{str(e)[:300]}).") from e
        self.sketch = (str(folder), model)
        return model

    def made_from(self, base, kind, **more):
        """Another kind of pipeline that shares the drawing model's parts (nothing is loaded twice)."""
        parts = dict(base.components)
        parts.update(more)
        import inspect
        wanted = set(inspect.signature(kind.__init__).parameters)
        pipe = kind(**{k: v for k, v in parts.items() if k in wanted})
        try:
            pipe.set_progress_bar_config(disable=True)
        except Exception:
            pass
        return pipe


MODELS = Models()


def _steps(share_from, share_to, steps, words):
    """What the libraries call after each step: tells the Forge how far along it is."""
    def after(pipe, step, timestep, kwargs):
        say(progress=share_from + (share_to - share_from) * (step + 1) / max(steps, 1),
            words=f"{words}, step {step + 1}")
        return kwargs
    return after


def sketch_lines(path, size):
    """A sketch as the sketch model wants it: white lines on black, nothing in between, at the drawing's size.
    A sketch on pale paper is turned over; a full-colour picture has its edges taken instead."""
    import numpy as np
    from PIL import Image, ImageFilter, ImageOps
    picture = Image.open(path).convert("RGB")
    grey = ImageOps.grayscale(picture)
    values = np.asarray(grey, np.float32)
    colourful = np.asarray(picture.convert("HSV"), np.float32)[..., 1].mean() > 40
    if colourful:                                       # a finished picture: its edges are its lines
        edges = np.asarray(grey.filter(ImageFilter.FIND_EDGES), np.float32)
        lines = edges > max(float(np.percentile(edges, 90)), 24.0)
    elif values.mean() > 127:                           # dark lines on pale paper
        lines = values < min(float(np.percentile(values, 50)) - 40.0, 180.0)
    else:                                               # pale lines on dark
        lines = values > max(float(np.percentile(values, 50)) + 40.0, 80.0)
    out = Image.fromarray((lines * 255).astype(np.uint8)).convert("RGB")
    out = ImageOps.contain(out, size, Image.LANCZOS)
    sheet = Image.new("RGB", size, (0, 0, 0))
    sheet.paste(out, ((size[0] - out.width) // 2, (size[1] - out.height) // 2))
    return sheet.point(lambda v: 255 if v > 96 else 0)


def do_hello(job):
    torch = MODELS.ready()
    device, kind, words = MODELS.card()
    have = {}
    for name in ("diffusers", "transformers", "accelerate", "safetensors", "PIL", "torchvision"):
        try:
            module = __import__(name)
            have[name] = getattr(module, "__version__", "yes")
        except Exception:
            have[name] = None
    return {"runs_on": words, "device": device, "half": kind == torch.float16, "torch": torch.__version__,
            "python": sys.version.split()[0], "have": have}


def do_draw(job):
    torch = MODELS.ready()
    from PIL import Image
    base = MODELS.drawing(job["model"], job.get("config"))
    width, height = int(job["width"]) // 8 * 8, int(job["height"]) // 8 * 8
    steps, count = int(job.get("steps", 28)), max(int(job.get("count", 1)), 1)
    out = Path(job["out"])
    out.mkdir(parents=True, exist_ok=True)
    common = dict(prompt=job["prompt"], negative_prompt=job.get("negative") or None, num_inference_steps=steps,
                  guidance_scale=float(job.get("guide", 5.0)))
    pictures = []
    for i in range(count):
        seed = int(job.get("seed", 1)) + i
        generator = torch.Generator("cpu").manual_seed(seed)
        after = _steps(i / count, (i + 1) / count, steps, f"Drawing picture {i + 1} of {count}")
        if job.get("redraw"):
            from diffusers import StableDiffusionXLImg2ImgPipeline
            pipe = MODELS.place(MODELS.made_from(base, StableDiffusionXLImg2ImgPipeline))
            start = Image.open(job["redraw"]).convert("RGB").resize((width, height), Image.LANCZOS)
            made = pipe(image=start, strength=float(job.get("change", 0.55)), generator=generator,
                        callback_on_step_end=after, **common).images[0]
        elif job.get("sketch") and job.get("sketch_model"):
            from diffusers import StableDiffusionXLControlNetPipeline
            pipe = MODELS.place(MODELS.made_from(base, StableDiffusionXLControlNetPipeline,
                                                 controlnet=MODELS.sketch_model(job["sketch_model"])))
            lines = sketch_lines(job["sketch"], (width, height))
            lines.save(out / "sketch_lines.png")
            made = pipe(image=lines, controlnet_conditioning_scale=float(job.get("hold", 0.6)),
                        control_guidance_end=float(job.get("until", 0.6)), width=width,
                        height=height, generator=generator, callback_on_step_end=after, **common).images[0]
        else:
            pipe = MODELS.place(base)
            made = pipe(width=width, height=height, generator=generator, callback_on_step_end=after,
                        **common).images[0]
        path = out / f"drawing_{seed}.png"
        made.save(path)
        pictures.append(str(path))
    return {"pictures": pictures}


def do_repaint(job):
    torch = MODELS.ready()
    from diffusers import StableDiffusionXLInpaintPipeline
    from PIL import Image
    base = MODELS.drawing(job["model"], job.get("config"))
    pipe = MODELS.place(MODELS.made_from(base, StableDiffusionXLInpaintPipeline))
    picture = Image.open(job["picture"]).convert("RGB")
    mask = Image.open(job["mask"]).convert("L")
    steps = int(job.get("steps", 24))
    made = pipe(prompt=job.get("prompt", ""), negative_prompt=job.get("negative") or None, image=picture,
                mask_image=mask, width=picture.width, height=picture.height, strength=float(job.get("change", 0.9)),
                num_inference_steps=steps, guidance_scale=float(job.get("guide", 5.0)),
                generator=torch.Generator("cpu").manual_seed(int(job.get("seed", 1))),
                callback_on_step_end=_steps(0.0, 1.0, steps, "Painting in what was hidden")).images[0]
    made = made.resize(picture.size, Image.LANCZOS)
    made.save(job["out"])
    return {"picture": job["out"]}


def do_cut(job):
    torch = MODELS.ready()
    import numpy as np
    from PIL import Image
    folder = str(job["model"])
    if MODELS.cutter is None or MODELS.cutter[0] != folder:
        try:
            from transformers import Sam2Model, Sam2Processor
        except ImportError as e:
            raise Problem("The maker's Python has no transformers new enough for the cut-out model. "
                          "\"Set up the maker.bat\" installs it.") from e
        device, _, _ = MODELS.card()
        try:
            model = Sam2Model.from_pretrained(folder, local_files_only=True).to(device).eval()
        except Exception as e:
            raise Problem(f"The cut-out model in {folder} could not be opened ({type(e).__name__}: "
                          f"{str(e)[:300]}).") from e
        try:
            processor = Sam2Processor.from_pretrained(folder, local_files_only=True)
        except Exception:                               # its small settings file is missing: the usual settings
            import transformers
            usual = (getattr(transformers, "Sam2ImageProcessorFast", None)
                     or getattr(transformers, "Sam2ImageProcessor", None))
            if usual is None:
                raise Problem("The cut-out model's small settings file is missing (models\\cutout\\"
                              "preprocessor_config.json). \"Set up the maker.bat\" fetches it.") from None
            processor = Sam2Processor(image_processor=usual())
        MODELS.cutter = (folder, model, processor)
    _, model, processor = MODELS.cutter
    device, _, _ = MODELS.card()
    picture = Image.open(job["picture"]).convert("RGB")
    names = list(job["boxes"])
    boxes = [[float(v) for v in job["boxes"][n]] for n in names]
    inputs = processor(images=picture, input_boxes=[boxes], return_tensors="pt").to(device)
    with torch.no_grad():
        got = model(**inputs, multimask_output=False)
    masks = processor.post_process_masks(got.pred_masks.cpu(), inputs["original_sizes"])[0]
    masks = np.asarray(masks.numpy() if hasattr(masks, "numpy") else masks)
    out = Path(job["out"])
    out.mkdir(parents=True, exist_ok=True)
    paths = {}
    for i, name in enumerate(names):
        mask = masks[i]
        while mask.ndim > 2:
            mask = mask[0]
        path = out / f"{name}.png"
        Image.fromarray((mask > 0).astype(np.uint8) * 255).save(path)
        paths[name] = str(path)
    return {"masks": paths}


JOBS = {"hello": do_hello, "draw": do_draw, "repaint": do_repaint, "cut": do_cut}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            job = json.loads(line)
        except json.JSONDecodeError:
            say(ok=False, error="That request could not be read.")
            continue
        do = job.get("do")
        if do == "bye":
            break
        if do == "unload":
            MODELS.unload()
            say(ok=True)
            continue
        if do not in JOBS:
            say(ok=False, error=f"The painting helper does not know how to \"{do}\".")
            continue
        try:
            say(ok=True, **JOBS[do](job))
        except Problem as e:
            say(ok=False, error=str(e))
        except Exception as e:                          # anything else: said briefly, in full in the log
            traceback.print_exc()
            words = str(e)[:300]
            if "out of memory" in words.lower():
                words = ("The graphics card ran out of memory. Close other programs that use it (a game, another "
                         "model), or choose the other card in the Forge's settings.")
                MODELS.unload()
            say(ok=False, error=f"The painting helper could not {do}: {words}", said=f"{type(e).__name__}: {e}"[:600])


if __name__ == "__main__":
    main()
