# Tested on

KaliburOfKuda 2D ships no AI model. This page says which models and which hardware it was built with, so you
can tell what to expect from your own. Other models of the same kinds should work in the same folders
(`docs/FORGE.md`); these are simply the ones that were on hand.

Last brought up to date: 2026-11-28, version 0.1.0a22.

## The computer

| | |
|---|---|
| Processor | Intel Core i5-12600K |
| Memory | 64 GB |
| Graphics card 1 | NVIDIA Quadro P6000, 24 GB (full precision only): the secretary and the drawing model |
| Graphics card 2 | NVIDIA GeForce RTX 3060, 12 GB (quick at half precision): the finishing models, and the screen |
| NVIDIA driver | 581.80 |
| System | Windows |
| Python | 3.12.1 (the programs; the maker's own Python is made from it) |
| In the maker's Python | PyTorch 2.14.1 (cu126), diffusers 0.43.0, transformers 5.24.1, accelerate 1.16.0 |

## The models

| Job | Model | File | Where from |
|---|---|---|---|
| The secretary | Qwen3-VL 8B Instruct | `Qwen3VL-8B-Instruct-Q4_K_M.gguf` (5.0 GB) with `mmproj-Qwen3VL-8B-Instruct-F16.gguf` (1.2 GB) | Qwen, on Hugging Face (GGUF builds) |
| The drawing model | Animagine XL 4.0 | `animagine-xl-4.0-opt.safetensors` (6.9 GB) | Cagliostro Research Lab, on Hugging Face |
| The sketch model | anime-painter (a sketch-following model for SDXL) | `diffusion_pytorch_model.safetensors` (2.5 GB) with `config.json` | xinsir, on Hugging Face |
| The cut-out model | SAM 2.1, hiera large | `model.safetensors` (0.9 GB) with `config.json` | Meta, on Hugging Face |

The secretary is run by llama-server (llama.cpp, a CUDA build), and the others in the maker's own Python
with PyTorch (the build named "cu126", which still runs on the Quadro P line), diffusers and transformers.

## What has been run, and what has not

| What | Where | How it went |
|---|---|---|
| Every automatic check | the build workspace: Linux, Python 3.13, drawing by software | all pass (see `docs/BUILD_LOG.md`) |
| A real drawing (1152 x 1728) made into a rig by the plain ways, and run | the build workspace | about 2.5 seconds to make; opens in under a second; about 12 to 15 ms a picture at 1080 pixels tall, drawn by software |
| Every automatic check (0.1.0a1) | the computer above | all pass: 186 ran, 2 skipped as meant for other systems |
| Every automatic check (0.1.0a9) | the computer above | all pass: 191 ran, 2 skipped as meant for other systems |
| `Make the default character.bat` (0.1.0a11) | the computer above | worked: Makiyama is in `default\`, and the program opens her when no rig is chosen |
| Every automatic check (0.1.0a12), with the default character in place | the computer above | all pass: 191 ran, 2 skipped as meant for other systems |
| Her mouth following a microphone, vowel shapes on | the computer above | works, by the owner's test |
| Repainting what her parts hide, with the drawing model | the computer above | works, by the owner's test |
| Spout2 into OBS Studio 33.0.3 (Spout2 Capture source, the plugin's installer from its Releases page) | the computer above | works: her picture with see-through surroundings, no keying |
| A character's credits naming the models used on her (0.1.0a9) | the computer above | written as meant; she opened and ran well |
| The painting helper on both cards | the computer above | worked: full precision on the Quadro P6000, half on the RTX 3060 (15 s) |
| The secretary: loaded, a job sheet from a sketch, pointing at a picture | the computer above | worked (41 s in all); its pointing was right to within a few pixels |
| The drawing model with the sketch model: loaded, 640 x 896, 16 steps | the computer above | worked (73 s in all); the picture was held too tightly to the sketch, since loosened |
| The cut-out model | the computer above | worked (4 s) |
| The drawing model, 768 x 1088, 24 steps, sketch held at 0.6 | the computer above | worked (92 s with loading): an anime figure on white now, but with stray shards of bright colour in her hair |
| Drawing again from a drawing | the computer above | worked (35 s); the change asked for (a red scarf) did not appear |
| Repainting a hidden patch on the RTX 3060 | the computer above | ran (10 s) but painted rubbish: the patch was handed over far too small. Mended in 0.1.0a3, not yet run again |
| A character drawn from a real line sketch (832 x 1216, 28 steps, sketch held at 0.6) | the computer above | worked, and well: her hair, eyes, ears and clothes followed the lines and the description; no stray colour |
| Her rig made with the models, tried out in KaliburOfKuda (see-through window) | the computer above | worked: she moves and looks right. Faults seen: one pale iris not found (that eye did not look about), and folds of her blouse taken into her hair. Both mended in 0.1.0a5 and seen mended by her (both eyes look about; most folds stay put) |
