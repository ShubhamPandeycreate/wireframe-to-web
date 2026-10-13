# Hand-Drawn Wireframe to Web Component Generator

> Transform hand-drawn UI sketches and paper wireframes into responsive, production-ready HTML with Tailwind CSS in real time, featuring live code streaming, sandboxed preview, and multi-turn conversational refinement.

---

## Overview

This project is an AI-powered UI prototyping system designed to bridge the gap between hand-drawn sketches and working frontend code. Users can sketch wireframes on a digital canvas or snap/upload photos of real paper drawings. The platform streams modern, semantic Tailwind CSS components in seconds, renders them in an isolated sandboxed iframe, and allows iterative conversational refinement.

### Key Features
- **Interactive Sketch Studio**: Freehand drawing pad with undo/redo, brush size/eraser, high-contrast 1024x1024 export, and quick-load UI wireframe presets.
- **Paper Wireframe Ingestion**: Drag-and-drop photo upload or direct webcam capture for physical paper sketches.
- **Dual AI Engine Strategy**:
  - **Primary (Cloud)**: **Gemini 3.8 Flash** via Google GenAI SDK for low-latency (~1-2s) real-time streaming, falling back to `gemini-3.5-flash`.
  - **Fallback (Local GPU)**: **Qwen3-VL** (`qwen3-vl:2b` by default; any pulled `*-vl` model is used if that one is absent) running locally via **Ollama** for 100% offline resilience and zero API dependency during presentations.
- **Server-Sent Events (SSE) Streaming**: Real-time token streaming direct to code view and preview renderer.
- **Live Code Editor & Sandboxed Preview**: Syntax-highlighted code viewer with instant HTML copy/download, alongside an isolated iframe with debounced Tailwind CSS CDN rendering.
- **Multi-Turn Conversational Refinement**: Chat-based styling modifications ("Make it dark mode", "Change button to green", "Add a pricing card").
- **Responsive Viewport Controls**: Instant desktop, tablet (768px), and mobile (375px) preview switches.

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
|  - Token Stream -> Live Syntax-Highlighted Code Editor                |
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
│   │   ├── main.py               # FastAPI entry point, CORS, SSE streaming route
│   │   ├── config.py             # Environment variables, engine toggle (gemini / ollama)
│   │   ├── services/
│   │   │   ├── gemini_service.py # Gemini Flash multimodal streaming handler   
│   │   │   ├── ollama_service.py # Local Ollama client (backup engine)
│   │   │   └── prompts.py        # System prompts and wireframe translation rules
│   │   └── schemas/
│   │       └── payload.py        # Pydantic models (GenerateRequest, ChatMessage)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Canvas.jsx        # Freehand sketch pad with undo, redo, and clear
│   │   │   ├── Preview.jsx       # Sandboxed iframe embedding Tailwind CSS CDN
│   │   │   ├── CodeView.jsx      # Read-only syntax-highlighted code editor
│   │   │   ├── ChatBar.jsx       # Natural language refinement input panel
│   │   │   ├── UploadModal.jsx   # Paper wireframe photo upload and webcam capture
│   │   │   └── LegendModal.jsx   # Visual cheat sheet of supported wireframe symbols
│   │   ├── hooks/
│   │   │   └── useGenerator.js   # SSE stream listener, state machine, and error handling
│   │   ├── App.jsx               # Main split-pane application shell
│   │   └── index.css
│   ├── package.json
│   └── vite.config.js
├── implementation_plan.md        # Detailed engineering and timeline specification
└── README.md
```

---

## Team & Responsibilities

| Team Member | Role | Focus Areas |
| :--- | :--- | :--- |
| **Team Head** (Person A) | Lead & Frontend Core | Project architecture, Digital Canvas studio, high-contrast image processing, Paper sketch & webcam modal, Legend UI. |
| **Teammate B** | Backend & AI Pipeline | FastAPI SSE streaming, Gemini Flash integration, local Ollama vision-model fallback, system prompts & multi-turn memory. |
| **Teammate C** | UI Preview & Refinement | Sandboxed iframe rendering with Tailwind CDN, live code editor, conversational chat bar, responsive viewports. |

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

### Cloud Fallbacks

When Gemini cannot answer - overloaded, timed out, or no key set - the request
moves on to other cloud providers, in this order, before any error is shown:

1. Gemini `GEMINI_MODEL`, then `GEMINI_FALLBACK_MODEL`
2. OpenRouter `OPENROUTER_MODEL` (default `google/gemma-4-31b-it:free`)
3. Grok `XAI_MODEL` (default `grok-4.7`)

A provider is skipped unless its key is set in `backend/.env`
(`OPENROUTER_API_KEY`, `XAI_API_KEY`), and a model must accept image input. A
fallback only starts if nothing has reached the browser yet: once part of a
page has streamed, a second model would begin it again from the top. If every
provider fails, the error card lists each one tried and why.

Tip: `GEMINI_FALLBACK_MODEL=gemini-3.5-flash-lite` is worth setting. The Lite
tier runs on separate capacity and has stayed up while the main Flash models
were returning 503.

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

`sample-photo.jpg` in the project root is a photographed wireframe for trying
it out.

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
- Strokes that touch merge into one contour, so a line drawn into a box is
  read as part of it.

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
| **Rectangle with internal 'X'** | Image Placeholder | Image container with high-res themed Unsplash URL |
| **Rounded box with short text** | Action Button | `<button class="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition">` |
| **Parallel horizontal lines** | Typography / Body | Semantic `<p>` or `<h2>` with realistic copy |
| **Adjacent vertical boxes** | Card Grid | Responsive `<div class="grid grid-cols-1 md:grid-cols-3 gap-6">` |
| **Small circle** | Avatar / Badge | `<img class="w-10 h-10 rounded-full">` or icon badge |
| **Labeled rectangles** | Form Input | Styled `<label>` and `<input class="border rounded-md px-3 py-2">` |

---

## License
Academic / Open Source Project. Built for demonstration and research purposes.
