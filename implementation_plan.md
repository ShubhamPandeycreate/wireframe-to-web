# Hand-Drawn Wireframe to Web Component Generator
## Project Implementation Plan

> **Transform hand-drawn UI sketches and paper wireframes into responsive, production-ready HTML with Tailwind CSS in real time, featuring live code streaming, sandboxed preview, and multi-turn conversational refinement.**

---

## 1. Project Overview & Scope

### 1.1 Objective
Build an interactive web application that accepts hand-drawn wireframes (via digital canvas or physical paper photos) and generates clean, modern web components styled with Tailwind CSS. The output is previewed live inside a sandboxed environment and can be iteratively modified using natural language chat.

### 1.2 Resource & Hardware Constraints
- **Budget**: $0 (100% free tier / open-source infrastructure).
- **Available Hardware**:
  - 1x Laptop with NVIDIA GeForce RTX 4060 (8 GB VRAM)
  - 1x Laptop with NVIDIA GeForce RTX 4050 (6 GB VRAM)
- **Team Size**: 3 students.
- **Duration**: ~2.5 weeks.

---

## 2. Infrastructure & Model Strategy

| Tier | Engine | Model | Latency | Deployment | Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Primary (Cloud)** | Google AI Studio | **Gemini 2.0 Flash** | ~1-2s (streaming) | Cloud API (Free tier) | High-speed primary code generator. Streams tokens at ~120-150 tps. Zero local compute load. |
| **Fallback (Local)** | Ollama | **Qwen2.5-VL (7B or 3B)** | ~3-6s | Local GPU (RTX 4060 / 4050) | Offline emergency runner. Operates without internet or external API dependencies if campus Wi-Fi drops. |

### Why This Dual Strategy Works:
1. **Gemini 2.0 Flash** provides instant multimodal token streaming via the Google GenAI SDK. Its generous free tier (15 RPM) easily supports student testing.
2. **Qwen2.5-VL** running via Ollama (`qwen2.5-vl:7b` requires ~5 GB VRAM in 4-bit quantization, fitting comfortably on both the 4060 and 4050 laptops) guarantees your viva presentation will never fail due to captive portals, network lag, or API rate limits.

---

## 3. Architecture & Data Flow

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
|       - Primary: Gemini 2.0 Flash (Streaming API)                     |
|       - Fallback: Local Ollama (Qwen2.5-VL via localhost:11434)       |
+-----------------------------------+-----------------------------------+
                                    |
                                    | SSE Token Stream (Raw HTML + Tailwind)
                                    v
+-----------------------------------------------------------------------+
|                         REAL-TIME PROCESSING                          |
|  - Token Stream -> Live Syntax-Highlighted Code Editor (Monaco/Prism) |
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

## 4. Visual Wireframe Conventions

To ensure consistent semantic translation, the model prompt enforces standard UI sketching shorthand:

| Wireframe Symbol | Semantic Translation | Generated HTML & Tailwind Component |
| :--- | :--- | :--- |
| **Top horizontal bar with text** | Navigation Header | `<nav class="flex justify-between items-center px-6 py-4 border-b">` |
| **Rectangle with an internal 'X'** | Image Placeholder | Styled image container with realistic Unsplash URL or placeholder |
| **Rounded box with short text** | Action Button | `<button class="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition">` |
| **Parallel horizontal lines** | Paragraph / Headings | Semantic `<p>` or `<h2>` tags with realistic copy (no "lorem ipsum") |
| **Side-by-side vertical boxes** | Card Grid | Responsive container `<div class="grid grid-cols-1 md:grid-cols-3 gap-6">` |
| **Small circle** | Avatar / Badge | `<img class="w-10 h-10 rounded-full">` or icon badge |
| **Labeled rectangles** | Form Fields | Styled `<label>` and `<input class="border rounded-md px-3 py-2">` |

---

## 5. System Prompt Specification

```python
WIREFRAME_SYSTEM_PROMPT = """
You are an expert frontend engineer and UI/UX designer.
Your task is to analyze the provided hand-drawn wireframe sketch and convert it into responsive, accessible, production-ready HTML styled with Tailwind CSS.

Core Translation Rules:
1. Header & Navigation: A top bar indicates a <nav> header. Include brand logo, nav links, and an action button.
2. Images: A rectangle with an internal 'X' represents an image. Use high-quality Unsplash image URLs fitting the topic.
3. Buttons: Rounded boxes with text are interactive buttons with clear hover/active states.
4. Typography: Parallel lines represent text blocks. Generate clean, realistic placeholder copy relevant to the layout.
5. Grid Cards: 2-4 adjacent boxes indicate a grid layout (e.g. grid grid-cols-1 md:grid-cols-3 gap-6).
6. Inputs: Rectangles with labels above or inside indicate form inputs.
7. Aesthetics: Apply modern design polish—clean typography, generous whitespace, subtle shadows (shadow-sm, shadow-md), and soft borders.

Output Guidelines:
- Return ONLY the clean HTML markup.
- Do NOT wrap your output in markdown code fences (no ```html ... ```).
- Do NOT include <html>, <head>, or <body> tags; return only the inner container component.
- All styles must use utility classes from Tailwind CSS.
"""
```

---

## 6. Project Directory Structure

```text
wireframe-generator/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI entry point, CORS, SSE streaming route
│   │   ├── config.py             # Environment variables, engine toggle (gemini / ollama)
│   │   ├── services/
│   │   │   ├── gemini_service.py # Gemini 2.0 Flash multimodal streaming handler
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
└── README.md
```

---

## 7. Division of Responsibilities (3-Person Team)

| Role | Team Member | Primary Focus | Key Deliverables |
| :--- | :--- | :--- | :--- |
| **Frontend & Canvas** | **Person A** | User Input & Sketch Studio | - `Canvas.jsx`: HTML5 canvas with mouse/touch support, stroke sizes, eraser, undo/redo stack.<br>- High-contrast 1024x1024 PNG export.<br>- `UploadModal.jsx`: File drag-and-drop & webcam snapshot for paper sketches.<br>- `LegendModal.jsx`: UI guide showing evaluators valid wireframe symbols. |
| **Backend & AI Pipeline** | **Person B** | AI Orchestration & Streaming | - `main.py`: FastAPI server with Server-Sent Events (`StreamingResponse`).<br>- `gemini_service.py`: Google GenAI SDK streaming client.<br>- `ollama_service.py`: Local Ollama Qwen2.5-VL integration.<br>- `prompts.py`: Multi-turn context manager and Markdown-fence sanitizer. |
| **Preview & Polish** | **Person C** | Rendering, UI & Presentation | - `Preview.jsx`: Isolated `iframe` with debounced DOM update preventing render flicker.<br>- `CodeView.jsx`: Live code streaming display with "Copy HTML" and "Download" buttons.<br>- `ChatBar.jsx`: Conversational refinement UI.<br>- Viewport switcher: Desktop (100%), Tablet (768px), Mobile (375px) toggle buttons. |

---

## 8. Implementation Timeline (2.5 Weeks)

### Week 1: Core Pipeline & Live Streaming
- **Days 1 - 2 (Setup & Standalone Verification)**
  - Person A initializes Vite + React project, sets up drawing canvas.
  - Person B sets up FastAPI, obtains Gemini API key, writes standalone Python script testing vision prompt on sample sketches.
  - Person C builds layout shell with two columns (Canvas on left, Preview/Code tabs on right).
- **Days 3 - 5 (Streaming Integration)**
  - Person B implements FastAPI SSE streaming endpoint.
  - Person A connects canvas export to backend trigger.
  - Person C connects frontend SSE reader to live code viewer and iframe.
  - **Milestone 1**: Draw a navbar and button, click Generate, watch code stream in and render in the iframe.

### Week 2: Refinement, Presets & Offline Engine
- **Days 6 - 7 (Conversational Multi-Turn)**
  - Person B implements chat turn memory so users can modify generated components.
  - Person C builds chat bar beneath the preview with quick-action chips ("Dark Mode", "Add Footer", "Round Corners").
- **Days 8 - 9 (Local Offline Runner & Paper Upload)**
  - Person B configures local Ollama runner on the RTX 4060 laptop.
  - Person A adds file upload and webcam snapshot for real paper drawings.
  - Person C adds responsive viewport switcher (Desktop, Tablet, Mobile).
  - **Milestone 2**: Complete round-trip pipeline supporting iterative modifications and offline execution.

### Week 3 (3 Days): Viva Rehearsal & Documentation
- **Day 10**: Build 3 one-click preset wireframes (SaaS Hero, Pricing Matrix, Login Card) so evaluators can test instantly without manual drawing.
- **Day 11**: Rehearse live demonstration sequence. Verify both Cloud and Local Ollama execution paths.
- **Day 12**: Finalize project report, system documentation, and architecture diagrams.

---

## 9. Live Viva Presentation Strategy (3 Minutes)

1. **The Instant Hook (0:00 - 1:00)**:
   - Open the application. Quickly sketch a top bar with three links, a large hero box with an 'X', and a rounded button labeled "Get Started".
   - Click **Generate Component**.
   - As tokens stream into the code viewer, the iframe renders a fully styled landing page hero with a navigation bar, a high-resolution Unsplash photo, and a styled button.
2. **The Conversational Edit (1:00 - 1:45)**:
   - Without redrawing, type in the chat bar:  
     *"Switch this to a dark slate theme and make the call-to-action button emerald green."*
   - Watch the component re-render in seconds. This proves the system understands structural hierarchy and maintains conversational state.
3. **The Real Paper Proof (1:45 - 2:30)**:
   - Hold up a physical notebook page with a pre-drawn 3-card pricing table.
   - Capture it via webcam or drop in a photo.
   - Run generation to show the system handles real physical drawings, not just sterile digital lines.
4. **Technical & Architecture Defense (2:30 - 3:00)**:
   - Highlight the zero-cost architecture: Gemini 2.0 Flash via Google AI Studio for cloud speed, backed by an offline local vision model on your laptop GPU for resilience. Show clean separation of concerns across the three teammates.
