# What is someone else's

KaliburOfKuda 2D's own files are all our own work under the MIT licence (`PROVENANCE.md`). Nothing of anyone
else's is inside this folder. To run, it uses the things below, which you install or download yourself; each
stays under its own licence. Licences are given as their projects state them (looked up while it was built, and each one below again on
2026-11-30 unless its line says otherwise); read each project's own page before you rely on one.

## To run the programs

| What | Used for | Licence |
|---|---|---|
| Python 3.11 or newer | everything | PSF licence |
| tkinter (Tcl/Tk, comes with Python) | the windows | BSD-style (Tcl/Tk licence) |
| numpy | the sums | BSD 3-clause |
| OpenCV (`opencv-python-headless`) | reading and writing pictures; the maker's own ways | Apache 2.0 (OpenCV itself; the package's own build scripts are MIT, and its page says the ready-built files carry FFmpeg under the LGPL) |
| soundcard (optional) | the microphone | BSD 3-clause |
| SpoutGL (optional) | sending pictures over Spout2 (it wraps the Spout SDK, BSD) | BSD (3-clause) |
| OpenGL (comes with the graphics driver) | drawing on the graphics card | the driver's own terms (not looked up) |
| OBS Studio, and the Spout2 plugin for OBS by Off World Live (both optional) | showing her in a stream; they are programs of their own that you install, and no part of either is here | GPL, each its own (OBS: version 2 or later) |

## To use KaliburForge's models (all optional)

| What | Used for | Licence |
|---|---|---|
| llama.cpp (`llama-server`) | runs the secretary | MIT |
| PyTorch, torchvision | run the drawing and cut-out models | BSD 3-clause |
| diffusers, transformers, accelerate, safetensors, huggingface_hub | load and run those models; fetch their small settings files | Apache 2.0 |
| Pillow | pictures inside the painting helper | MIT-CMU (called HPND before its version 11) |
| NVIDIA's driver and `nvidia-smi` | the graphics cards | NVIDIA's own terms (not looked up) |

## The models KaliburForge was built with (none is shipped)

| Model | Whose | Licence |
|---|---|---|
| Qwen3-VL 8B Instruct | Qwen (Alibaba Cloud) | Apache 2.0 |
| Animagine XL 4.0 | Cagliostro Research Lab | CreativeML Open RAIL++-M |
| anime-painter | xinsir | Apache 2.0 |
| SAM 2.1 (hiera large) | Meta | Apache 2.0 |

A model's licence can reach what you make with it. The drawing model's licence, as its makers describe it,
lays no claim to the pictures made with the model, leaves you answerable for them and for how they are used,
and forbids certain uses: read it before you share a character drawn by it.

## Art

No art is shared with the code except the one default character (`default\Makiyama\`), whose own
`CREDITS.txt` says who and what made her: AI-generated, from concept art made with Grok by xAI, drawn and
repainted by the drawing model named above. The made-up test critter is drawn by our own code (`tests/support/critter.py`).
