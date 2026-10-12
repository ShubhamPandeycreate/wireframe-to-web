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

### Paper Photo Cleanup

Photos of paper arrive skewed, unevenly lit and surrounded by desk. Before a
photo reaches the model it goes through an OpenCV pass in the backend
(`POST /api/preprocess`, `app/services/preprocess.py`):

1. Downscale to a 1600px working edge.
2. Canny edges, then the largest convex 4-point contour covering 25-95% of the
   frame is taken as the sheet.
3. `getPerspectiveTransform` + `warpPerspective` flatten it to a rectangle.
4. Divide out the lighting gradient, adaptive-threshold to black strokes on
   white, then median blur and a morphological close to rejoin broken strokes.

Each stage degrades gracefully: with no page outline found the image is still
cleaned, and if the backend is unreachable the original photo is used. The
upload dialog reports which happened and can switch back to the original.

`sample-photo.jpg` in the project root is a photographed wireframe for trying
it out.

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
