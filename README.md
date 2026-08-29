# UI Sketch to Code

Turn a hand-drawn wireframe or UI screenshot into editable HTML/CSS.

## What is included

- Streamlit interface for image upload and live HTML preview.
- Three detector modes:
  - `Heuristic`: works immediately and uses image processing to find likely UI regions.
  - `YOLO`: uses a custom Ultralytics YOLO model when `models/ui-elements.pt` exists.
  - `Auto`: uses YOLO when available and otherwise falls back to the heuristic detector.
- Deterministic HTML/CSS generator that preserves the detected positions.
- Optional Ollama integration for an LLM-generated version of the code.
- YOLO dataset configuration and a training script.

The heuristic detector is intentionally a functional baseline, not a replacement for a
trained detector. It is useful for proving the full product flow before collecting and
labeling data.

## Quick start

```bash
cd /home/chand/ui-sketch-to-code
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-single.txt
streamlit run app.py
```

Open the local URL printed by Streamlit, upload a sketch, and click **Generate code**.

The easiest version to run is the single-file application in `app.py`. The `app/`
directory contains the same functionality split into modules for development.

If your machine does not have `python3`, use the Python executable from your Conda
installation instead.

## Optional YOLO model

Place a trained Ultralytics model at:

```text
models/ui-elements.pt
```

The expected class names are:

```text
button
input
image
text
navbar
card
checkbox
icon
```

You can also select a different model path in the sidebar.

## Optional local LLM

Install Ollama separately, pull a code model, and start the Ollama server:

```bash
ollama pull codellama:7b
```

Then select **Ollama** in the app sidebar. The deterministic generator remains the
fallback if Ollama is not reachable.

## Train YOLO

The training workflow is:

1. Download a YOLO-format UI dataset ZIP.
2. Install the PyTorch build that matches your GPU from the official PyTorch selector.
3. Install the YOLO package.
4. Import the dataset ZIP.
5. Start training.

Install YOLO:

```bash
python -m pip install -r requirements-yolo.txt
```

Import a downloaded dataset:

```bash
python training/prepare_dataset.py --zip "C:\Users\chand\Downloads\ui-dataset.zip"
```

The archive should contain YOLO images, labels, and a dataset YAML. If it does not
match the class list in `training/ui-elements.yaml`, update that YAML before training.

Start training with automatic GPU selection:

```bash
python training/train.py
```

Use a smaller batch if you have limited VRAM:

```bash
python training/train.py --batch 4
```

Resume an interrupted run:

```bash
python training/train.py --resume
```

The script automatically copies the best checkpoint to:

```text
models/ui-elements.pt
```

Check the GPU and Python setup before training:

```bash
python training/check_setup.py
```

For each image, a label file contains one line per object:

```text
class_id center_x center_y width height
```

All coordinates are normalized to the range `0..1`.

## Project layout

```text
app/
  code_generator.py  Layout elements -> HTML/CSS
  detector.py        Heuristic and YOLO detectors
  models.py          Shared data structures
  streamlit_app.py   Web interface
training/
  check_setup.py      GPU and dependency check
  prepare_dataset.py  Dataset ZIP importer
  train.py            Main training entry point
  train_yolo.py      Ultralytics training entry point
  ui-elements.yaml   YOLO dataset definition
app.py               Single-file application
requirements.txt
```

## Resume-ready description

> Built a sketch-to-code web application that detects UI components from wireframes,
> converts their spatial layout into responsive HTML/CSS, and renders the generated
> page live. Added an interchangeable YOLOv8 inference path and a reproducible training
> pipeline for custom UI-element detection.
# sketch-to-code
