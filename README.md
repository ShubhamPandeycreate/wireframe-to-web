# Hand-Drawn Wireframe to Web Component Generator

> Transform hand-drawn UI sketches and paper wireframes into responsive, production-ready HTML with Tailwind CSS in real time, featuring live code streaming, sandboxed preview, and multi-turn conversational refinement.

---

## Overview

> Presenting this? `DEMO.md` is a six-minute walkthrough.

This project is an AI-powered UI prototyping system designed to bridge the gap between hand-drawn sketches and working frontend code. Users can sketch wireframes on a digital canvas or snap/upload photos of real paper drawings. The platform streams modern, semantic Tailwind CSS components in seconds, renders them in an isolated sandboxed iframe, and allows iterative conversational refinement.

### Key Features
- **Three engines, one sketch**: the same drawing can be turned into a page by
  a classical computer-vision pipeline, a cloud vision model, or a local one.
  - **Classical CV**: OpenCV only. No model, no network, about half a second,
    and the same sketch always gives the same page.
  - **Cloud**: Gemini Flash, with a chain of fallback models and then
    Groq and OpenRouter behind it.
  - **Local**: a vision model under Ollama (`qwen3-vl:2b`), for when there is
    no internet. It is given the classical detector's reading of the layout to
    work from.
- **Interactive Sketch Studio**: Freehand drawing pad with undo/redo, brush size/eraser, and quick-load wireframe presets.
- **Paper Wireframe Ingestion**: Upload or photograph a sketch on paper. The photo is found in the frame, flattened to its true proportions and cleaned before use.
- **CV Pipeline view**: every intermediate image of the classical pipeline, from the photo to the labelled detections.
- **Live streaming preview**: output streams into an origin-isolated iframe, with desktop, tablet (768px) and mobile (375px) widths.
- **Conversational refinement**: "make it dark", "add a pricing card" (cloud and local engines).
- **Every page carries an image and a footer**, whichever engine made it.
- **Measured**: a labelled dataset and scoring harness for the detector (`backend/eval/`).

---

## System Architecture

```
+-----------------------------------------------------------------------+
|                             USER INTERACTION                          |
|  [Canvas Draw (Mouse/Touch)]   OR   [Paper Photo Upload / Webcam]     |
+-----------------------------------+-----------------------------------+
                                    |
                                    | Base64 PNG (1024x1024)
                                    v
+-----------------------------------------------------------------------+
|                         FRONTEND (React + Vite)                       |
|  - Manages drawing state, undo/redo history, and image export         |
|  - Initiates Server-Sent Events (SSE) stream request                  |
|  - Maintains chat history for iterative modifications                 |
+-----------------------------------+-----------------------------------+
                                    |
                                    | POST /api/generate (SSE)
                                    v
+-----------------------------------------------------------------------+
|                         BACKEND (FastAPI)                             |
|  1. Ingests base64 image and chat context                             |
|  2. Injects Wireframe Semantic Rules into System Prompt               |
|  3. Dispatches request to active engine:                              |
|       - Primary: Gemini 3.8 Flash (Streaming API)                     |
|       - Fallback: Local Ollama (Qwen3-VL via localhost:11434)         |
+-----------------------------------+-----------------------------------+
                                    |
                                    | SSE Token Stream (Raw HTML + Tailwind)
                                    v
+-----------------------------------------------------------------------+
|                         REAL-TIME PROCESSING                          |
|  - Token Stream -> Live Code Viewer (with Copy & HTML Export)         |
|  - Debounced Render -> Sandboxed <iframe> with Tailwind CSS CDN       |
+-----------------------------------+-----------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|                         ITERATIVE REFINEMENT                          |
|  User: "Change theme to dark mode and make the button green"          |
|  -> Appends text turn to context and streams updated component        |
+-----------------------------------------------------------------------+
```

---

## Repository Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI routes: status, generate (SSE), preprocess, pipeline
│   │   ├── config.py               # Settings from backend/.env
│   │   ├── services/
│   │   │   ├── preprocess.py       # Find the sheet, flatten it, threshold to strokes
│   │   │   ├── detect.py           # Contours to a tree of wireframe elements
│   │   │   ├── emit.py             # Element tree to Tailwind HTML, and to a text outline
│   │   │   ├── cv_service.py       # The classical engine: preprocess, detect, emit
│   │   │   ├── debug_view.py       # Every pipeline stage as an image
│   │   │   ├── gemini_service.py   # Cloud engine and its chain of models
│   │   │   ├── fallback_service.py # Groq and OpenRouter, tried after Gemini
│   │   │   ├── ollama_service.py   # Local engine
│   │   │   └── prompts.py          # Notation guide and output rules for the models
│   │   └── schemas/payload.py      # Request and response models
│   ├── eval/                       # Dataset generator, scoring harness, results
│   ├── tests/                      # unittest suites
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Canvas.jsx          # Sketch pad, presets
│   │   │   ├── UploadModal.jsx     # Photo upload, webcam, cleanup preview
│   │   │   ├── Preview.jsx         # Sandboxed live preview
│   │   │   ├── CodeView.jsx        # Generated HTML, copy and download
│   │   │   ├── PipelineView.jsx    # CV pipeline stages
│   │   │   ├── ChatBar.jsx         # Refinement input
│   │   │   └── LegendModal.jsx     # Notation cheat sheet
│   │   ├── hooks/useGenerator.js   # SSE client and generation state
│   │   ├── lib/                    # Output sanitiser, document shells, image helpers
│   │   └── App.jsx
│   └── package.json
├── start.bat                       # One-click launcher (Windows)
├── DEMO.md                         # A walkthrough for presenting the project
├── sample-photo.jpg                # Synthetic tilted wireframe render to try uploads with
├── test-wireframe.png              # A hand-drawn sketch
├── PROPOSED_CHANGES.pdf            # Change report
├── LICENSE                         # MIT License
└── README.md
```

---

## Team & Responsibilities

| Role | Focus Areas |
| :--- | :--- |
| **Lead & Frontend Core** | Project architecture, Digital Canvas studio, high-contrast image processing, Paper sketch & webcam modal, Legend UI. |
| **Backend & AI Pipeline** | FastAPI SSE streaming, Gemini Flash integration, local Ollama vision-model fallback, system prompts & multi-turn memory. |
| **UI Preview & Refinement** | Sandboxed iframe rendering with Tailwind CDN, live code viewer, conversational chat bar, responsive viewports. |

---

## Quick Start Guide

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm
- (Optional for offline fallback) Ollama with a vision model installed, e.g. `ollama pull qwen3-vl:2b`.

### Windows: one-click start

Double-click **`start.bat`** in the project root. On first run it creates the
backend virtualenv, installs both sets of dependencies and copies
`backend/.env.example` to `backend/.env`; on every run it launches the API and
the dev server in their own windows and opens the browser.

Without a `GEMINI_API_KEY` in `backend/.env` the app runs in **demo mode** and
returns the same canned component for every sketch, with a "Demo Mode" badge in
the header. Get a free key at https://aistudio.google.com/apikey.

The manual steps below are the same thing by hand, and are what to use on
macOS/Linux.

> **Security note:** The backend binds `HOST=0.0.0.0` by default and has no authentication or rate limiting. It is intended for local use only—set `HOST=127.0.0.1` or place it behind authentication and rate limiting before exposing it on a shared network or the internet.

### 1. Backend Setup
```bash
cd backend
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env and supply your GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### Cloud Engine and Fallbacks

The cloud engine tries providers in this order and stops at the first that
answers:

1. Gemini `GEMINI_MODEL`
2. each model in `GEMINI_FALLBACK_MODEL` (comma-separated)
3. Groq, each model in `GROQ_MODEL`
4. OpenRouter, each model in `OPENROUTER_MODEL`

**The free Gemini tier allows 20 requests a day per model.** That is the limit
that matters for a demo: twenty generations and a model refuses until the next
day. Each model has its own allowance and a refusal comes back in about a
second, so the default fallback list includes seven models (`gemini-3.7-flash`
through `gemini-flash-lite-latest`), including Lite models on separate capacity.
Usage is shown at https://ai.dev/rate-limit.

Groq and OpenRouter are skipped unless `GROQ_API_KEY` / `OPENROUTER_API_KEY` are
set in `backend/.env`. Groq comes first because it answers in about seven
seconds. It serves no model that reads images, so it is sent the classical
detector's description of the sketch in words instead of the picture; a sketch
the detector cannot read skips it. OpenRouter is sent the sketch itself, but
its free models are often throttled and took minutes when measured. A reply
that is not a page (too short, or no markup) counts as a failure. A fallback
only starts if nothing has reached the browser yet; once part of a page has
streamed, a second model would begin it again, so that case is reported as an
error and what arrived is kept. If every provider fails, the error card lists
each one tried and why.

### Local Engine

Any vision model pulled into Ollama works; `OLLAMA_MODEL` picks one, and if it
is not pulled the service falls back to `qwen2.5vl`, then any other vision
model. Small local models read structure poorly, so the request includes the
classical detector's outline of the sketch ("a form in a centred card: a
title, 2 labelled input fields, a full-width submit button"). With it the
sign-in preset becomes a form; without it, two buttons.

### Paper Photo Cleanup

Photos of paper arrive skewed, unevenly lit and surrounded by desk. Before a
photo reaches the model it goes through an OpenCV pass in the backend
(`POST /api/preprocess`, `app/services/preprocess.py`):

1. Downscale to a 1600px working edge.
2. Canny edges, then the largest convex 4-point contour covering 25-95% of the
   frame is taken as the sheet.
3. Recover the sheet's true proportions from its four corners, then
   `getPerspectiveTransform` + `warpPerspective` flatten it to a rectangle of
   that shape.
4. Divide out the lighting gradient and adaptive-threshold to black strokes on
   white.

Step 3 matters because measuring the quadrilateral's sides is not enough: the
far edge of a tilted sheet looks shorter. Under a pinhole camera with square
pixels and a centred principal point, the two pairs of opposite edges give two
vanishing directions that must be perpendicular in space, which fixes the focal
length and with it the width-to-height ratio (Zhang and He, 2007). Head-on, the
focal length is unconstrained, so an implausible one is treated as a bad solve
and the side lengths are used instead - they are accurate in exactly that case.

Each stage degrades gracefully: with no page outline found the image is still
cleaned, and if the backend is unreachable the original photo is used. The
upload dialog reports which happened and can switch back to the original.

`sample-photo.jpg` in the project root is a synthetic tilted wireframe render
for trying it out.

### Classical CV Engine

A third engine alongside Gemini and Ollama that uses no model at all
(`app/services/detect.py`, `emit.py`). It reads the same notation the prompts
describe to the vision models, by measurement:

| Notation | Read as | How |
|---|---|---|
| Box with an internal X | image | ink sampled along both diagonals |
| Wide bar near the top | nav | aspect ratio and position |
| Small box | button | size and aspect ratio |
| Very wide short box | input | aspect ratio |
| Horizontal stroke | text | thinner than any box |
| Heavier stroke | heading | 1.3x the sketch's median line weight |
| Small circle | avatar | circularity `4*pi*A/P^2` |
| Box holding others | card | containment |

Contours come from `findContours(RETR_TREE)`; keeping only even hierarchy
depths yields one contour per drawn shape, because an outline produces both the
outside of its stroke and the hole it encloses. Siblings that overlap
vertically become a row, and a row of cards becomes a responsive grid. The
result is emitted as Tailwind deterministically, in about half a second.

Layout comes from geometry too: a picture beside a stack of lines becomes two
columns; a box holding stacked fields is a form whose last field is the submit
button; several lines above a button in a card make a priced plan; something
drawn in the middle is centred.

It is also built to survive what people upload. White-on-black is inverted,
faint notebook rules are dropped, transparent backgrounds are flattened, small
images are enlarged, a line drawn into a box is separated from it, and an image
with hundreds of shapes - a photograph, a texture - is refused in a couple of
seconds rather than processed. Of fifteen variations on one sketch (blue pen,
faint pencil, ruled paper, a shadow across the photo, 200px, 4000px and so on)
thirteen are read exactly.

The **CV Pipeline** tab shows every intermediate image for the sketch last
generated from - input, edge map, page outline, flattened sheet, binarised
strokes, and the detections boxed by kind - produced by the same functions the
engine runs (`POST /api/pipeline`).

### Evaluation

`backend/eval/` holds a labelled dataset and a scoring harness. Sketches are
drawn programmatically, so every box and class is known exactly, and each is
also photographed by a simulated pinhole camera (tilt, uneven light, noise)
with its homography stored so labels can follow the pixels through the
pipeline's own warp. The images are regenerated from a seed, not stored.

```bash
cd backend
.venv\Scripts\python.exe -m eval.generate_dataset
.venv\Scripts\python.exe -m eval.evaluate
.venv\Scripts\python.exe -m eval.vlm_baseline --count 6
```

Held-out test split, 30 sketches, matched at IoU >= 0.5
(full per-class tables in `eval/results.md`):

| Pipeline | F1 | mean IoU |
|---|---:|---:|
| Flat sketch | 1.000 | 0.963 |
| Photo, full pipeline | 0.986 | 0.907 |
| Photo, no perspective correction | 0.674 | 0.909 |
| Photo, Otsu instead of adaptive threshold | 0.994 | 0.908 |
| Photo, plus 3x3 median denoise | 0.987 | 0.907 |
| Photo, plus morphological closing of the ink | 0.965 | 0.798 |

| Sheet proportions (true value 1.000) | Mean error | Worst |
|---|---:|---:|
| Side lengths of the quadrilateral | 0.070 | 0.234 |
| Pinhole model | 0.001 | 0.003 |

What the measurements say:

- **Perspective correction is the stage that matters**: removing it costs 31
  points of F1.
- **The pinhole model recovers the sheet's shape** to within 0.3% on every
  test photo, where side lengths are off by 7% on average and 23% at worst.
- **Two cleanup steps are off by default.** Closing the ink lowers both F1
  and box accuracy. A 3x3 median filter is neutral on this dataset but
  fragments the thin lines of a real hand-drawn sketch: on the bundled sample
  it turned nine lines into headings where two were drawn. Both are kept as
  switches so the table can keep showing their effect. The closing step
  originally had the wrong polarity and was erasing strokes; the evaluation
  is what exposed that.
- Otsu scores slightly above the adaptive threshold here. The adaptive one is
  kept because the dataset has no shadows, which is the case it exists for.

Against the vision-language model (`eval/results_vlm.md`), on element counts
for 6 photographed sketches: the classical pipeline was off by 7% of elements,
the model by 57%. Two caveats, both spelled out in that file. The model is
asked to write a polished page, so merging three sketched lines into one
paragraph is it doing its job; the gap shows the classical pipeline is more
*faithful and predictable*, not that it makes a better web page. And that
table predates the current dataset render - the provider was unavailable when
it was last re-run.

**Limits.**

- The dataset is synthetic: clean strokes, one layout family, no shadows or
  creases. Scores on real photographs will be lower, and that has not been
  measured.
- The simulated camera satisfies the pinhole model's assumptions exactly. A
  real phone has lens distortion, and a cropped photo moves the principal
  point off centre; both will cost accuracy in the proportion estimate.
- A sketch drawn sideways is not read, and neither is one drawn very small on
  a large canvas.
- A line that runs into a box is separated from it, but strokes that overlap
  in more tangled ways still merge into one shape.
- A wide button and an input field are the same shape. Inside a form the last
  field is taken to be the button; elsewhere it stays an input.

### Tests

Both suites use the language's built-in runner, so there is no test dependency
to install.

```bash
cd frontend && npm test
```

```bash
cd backend && .venv\Scripts\python.exe -m unittest discover -s tests -t .
```

---

## Visual Wireframe Notation Guide

| Wireframe Symbol | Semantic Translation | Generated Tailwind Component |
| :--- | :--- | :--- |
| **Top horizontal bar with text** | Navigation Header | `<nav class="flex justify-between items-center px-6 py-4 border-b">` |
| **Rectangle with internal 'X'** | Image Placeholder | Image container with seeded Picsum URL (`picsum.photos`) |
| **Rounded box with short text** | Action Button | `<button class="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition">` |
| **Parallel horizontal lines** | Typography / Body | Semantic `<p>` or `<h2>` with realistic copy |
| **Adjacent vertical boxes** | Card Grid | Responsive `<div class="grid grid-cols-1 md:grid-cols-3 gap-6">` |
| **Small circle** | Avatar / Badge | `<img class="w-10 h-10 rounded-full">` or icon badge |
| **Labeled rectangles** | Form Input | Styled `<label>` and `<input class="border rounded-md px-3 py-2">` |

---

## License
Released under the [MIT License](LICENSE).
