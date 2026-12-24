import os
import subprocess
import time

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Wireframe to Web - Technical Documentation & Presentation Guide</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

    @page {
      size: A4;
      margin: 12mm 13mm 12mm 13mm;
    }

    * {
      box-sizing: border-box;
      -webkit-print-color-adjust: exact !important;
      print-color-adjust: exact !important;
    }

    body {
      font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 8.4pt;
      line-height: 1.42;
      color: #1e293b;
      background-color: #ffffff;
      margin: 0;
      padding: 0;
    }

    h1, h2, h3, h4 {
      font-family: 'Plus Jakarta Sans', sans-serif;
      color: #0f172a;
      font-weight: 700;
      margin-top: 0.8em;
      margin-bottom: 0.25em;
      line-height: 1.2;
    }

    h1 {
      font-size: 17pt;
      font-weight: 800;
      letter-spacing: -0.03em;
      color: #0f172a;
      margin-top: 0;
    }

    h2 {
      font-size: 11pt;
      letter-spacing: -0.02em;
      border-left: 3.5px solid #2563eb;
      padding-left: 6px;
      margin-top: 8pt;
      margin-bottom: 4pt;
    }

    h3 {
      font-size: 9pt;
      color: #1e40af;
      margin-top: 6pt;
      margin-bottom: 3pt;
    }

    p {
      margin-top: 0;
      margin-bottom: 0.35em;
    }

    .badge {
      display: inline-block;
      font-size: 7pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 2px 7px;
      border-radius: 9999px;
      margin-right: 4px;
    }
    .badge-blue { background: #dbeafe; color: #1e40af; }
    .badge-green { background: #dcfce7; color: #15803d; }
    .badge-purple { background: #f3e8ff; color: #6b21a8; }
    .badge-amber { background: #fef3c7; color: #b45309; }

    .header-box {
      background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
      color: #ffffff;
      padding: 14px 18px;
      border-radius: 10px;
      margin-bottom: 12px;
    }
    .header-box h1 {
      color: #ffffff;
      margin-bottom: 4px;
      font-size: 19pt;
    }
    .header-box p {
      color: #94a3b8;
      font-size: 8.8pt;
      margin-bottom: 0;
      line-height: 1.35;
    }
    .header-meta {
      display: flex;
      gap: 16px;
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px solid #334155;
      font-size: 7.8pt;
      color: #cbd5e1;
    }

    .callout {
      background-color: #f8fafc;
      border: 1px solid #e2e8f0;
      border-left: 3.5px solid #2563eb;
      border-radius: 5px;
      padding: 5px 9px;
      margin: 4px 0;
    }
    .callout-success {
      background-color: #f0fdf4;
      border-color: #bbf7d0;
      border-left-color: #16a34a;
    }
    .callout-warning {
      background-color: #fffbeb;
      border-color: #fef3c7;
      border-left-color: #d97706;
    }
    .callout-title {
      font-weight: 700;
      font-size: 8.2pt;
      margin-bottom: 1px;
      color: #0f172a;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      margin: 4px 0 6px 0;
      font-size: 7.6pt;
    }
    th, td {
      padding: 3.5px 6px;
      text-align: left;
      border: 1px solid #e2e8f0;
    }
    th {
      background-color: #f1f5f9;
      color: #0f172a;
      font-weight: 700;
    }
    tr:nth-child(even) {
      background-color: #f8fafc;
    }

    .diagram-container {
      background-color: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 6px;
      padding: 8px 10px;
      margin: 6px 0;
    }

    .flow-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      margin-bottom: 6px;
    }
    .flow-card {
      flex: 1;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 5px;
      padding: 6px 8px;
      text-align: center;
      font-size: 7.5pt;
    }
    .flow-card strong {
      display: block;
      color: #0f172a;
      font-size: 8pt;
      margin-bottom: 1px;
    }
    .flow-arrow {
      color: #64748b;
      font-weight: bold;
      font-size: 9pt;
    }

    code {
      font-family: 'JetBrains Mono', Consolas, monospace;
      font-size: 7.8pt;
      background-color: #f1f5f9;
      color: #0f172a;
      padding: 1px 4px;
      border-radius: 3px;
      border: 1px solid #e2e8f0;
    }

    .qa-box {
      margin-bottom: 8px;
      border: 1px solid #e2e8f0;
      border-radius: 5px;
      background: #ffffff;
      padding: 7px 10px;
    }
    .qa-question {
      font-weight: 700;
      color: #1e3a8a;
      font-size: 8.8pt;
      margin-bottom: 2px;
      display: flex;
      align-items: baseline;
      gap: 5px;
    }
    .qa-answer {
      font-size: 8.2pt;
      color: #334155;
      line-height: 1.45;
    }

    .page-break {
      page-break-before: always;
    }

    .grid-2 {
      display: flex;
      gap: 10px;
    }
    .grid-2 > div {
      flex: 1;
    }

    .grid-4 {
      display: flex;
      gap: 8px;
    }
    .grid-4 > div {
      flex: 1;
    }

    .stat-card {
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 8px 10px;
      text-align: center;
    }
    .stat-number {
      font-size: 15pt;
      font-weight: 800;
      color: #2563eb;
      line-height: 1;
    }
    .stat-label {
      font-size: 7pt;
      font-weight: 600;
      color: #64748b;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      margin-top: 3px;
    }

    ul, ol {
      margin-top: 2px;
      margin-bottom: 6px;
      padding-left: 18px;
    }
    li {
      margin-bottom: 2px;
    }

    .footer-bar {
      margin-top: 14px;
      padding-top: 6px;
      border-top: 1px solid #e2e8f0;
      display: flex;
      justify-content: space-between;
      font-size: 7.5pt;
      color: #94a3b8;
    }
  </style>
</head>
<body>

  <!-- ==================== PAGE 1 ==================== -->
  <div class="header-box">
    <div style="display: flex; gap: 6px; margin-bottom: 6px;">
      <span class="badge badge-blue">Technical Documentation</span>
      <span class="badge badge-green">Presentation & Defense Guide</span>
      <span class="badge badge-purple">Production Ready</span>
    </div>
    <h1>Wireframe to Web</h1>
    <p>Real-Time Hand-Drawn UI Synthesis with Classical Computer Vision, Hybrid Vision-Language Models, and Perspective-Corrected Paper Ingestion.</p>
    <div class="header-meta">
      <div><strong>Authors:</strong> Development & Research Team</div>
      <div><strong>Target Audience:</strong> Presenters, Engineers & Technical Reviewers</div>
      <div><strong>Version:</strong> 1.0 (October 2026)</div>
    </div>
  </div>

  <h2>1. Executive Summary (The 60-Second Pitch)</h2>
  <p><strong>Wireframe to Web</strong> bridges the gap between whiteboard brainstorming and software engineering. It takes hand-drawn wireframes—sketched on a digital canvas or photographed on physical paper—and generates clean, responsive, production-ready <strong>HTML with Tailwind CSS</strong> in real time.</p>
  
  <div class="grid-4" style="margin: 8px 0 10px 0;">
    <div class="stat-card">
      <div class="stat-number">&lt; 0.5s</div>
      <div class="stat-label">Classical CV Speed</div>
    </div>
    <div class="stat-card">
      <div class="stat-number">0.1%</div>
      <div class="stat-label">Perspective Error (Pinhole)</div>
    </div>
    <div class="stat-card">
      <div class="stat-number">~100 t/s</div>
      <div class="stat-label">Local Edge GPU Inference</div>
    </div>
    <div class="stat-card">
      <div class="stat-number">0.986</div>
      <div class="stat-label">Full Pipeline F1 Score</div>
    </div>
  </div>

  <p>Rather than relying solely on cloud AI, the system introduces a <strong>three-tier hybrid architecture</strong>:</p>
  <ul>
    <li><strong>Classical Computer Vision Engine:</strong> Pure OpenCV geometry. Zero machine learning, zero network calls, runs in 0.5s, 100% deterministic.</li>
    <li><strong>Cloud Vision Model:</strong> Google Gemini 3.8 Flash with ordered quality fallbacks (Groq & OpenRouter). Delivers modern aesthetics and context copywriting.</li>
    <li><strong>Local Edge AI Engine:</strong> Offline Ollama vision model running on consumer GPUs (6GB+ VRAM) at ~100 tokens/sec with our reasoning-bypass prefill.</li>
  </ul>

  <h2>2. Problem Statement & Commercial Need</h2>
  <div class="callout callout-warning">
    <div class="callout-title">The Problem: The "Napkin-to-Prototype" Bottleneck</div>
    <p style="margin:0;">Product managers, UX designers, and founders spend hours manually converting paper sketches into digital code. Existing cloud Vision-Language Models (VLMs) suffer from 5–60s latencies, token consumption costs, non-deterministic drift, and an inability to process tilted camera photos.</p>
  </div>
  <ul>
    <li><strong>Design Hand-off Delays:</strong> Days wasted hand-coding wireframes before validating core layout hypotheses with clients or stakeholders.</li>
    <li><strong>Distortion in Real-World Photos:</strong> Phone photos taken from tilted angles distort paper shapes into trapezoids, confusing standard AI models.</li>
    <li><strong>Enterprise Privacy & Air-Gapped Needs:</strong> Financial, healthcare, and defense organizations forbid transmitting proprietary sketches to cloud APIs.</li>
  </ul>

  <h2>3. System Architecture & Ingestion Flow</h2>
  <div class="diagram-container">
    <div class="flow-row">
      <div class="flow-card" style="background:#eff6ff; border-color:#93c5fd;">
        <strong>1. Ingestion Layer</strong>
        Canvas Pad / Paper Photo Upload
      </div>
      <div class="flow-arrow">➔</div>
      <div class="flow-card" style="background:#f0fdf4; border-color:#86efac;">
        <strong>2. OpenCV Preprocess</strong>
        Canny, 4-Point Find, Pinhole Homography
      </div>
      <div class="flow-arrow">➔</div>
      <div class="flow-card" style="background:#faf5ff; border-color:#d8b4fe;">
        <strong>3. Dispatch Router</strong>
        FastAPI /api/generate Engine Selector
      </div>
    </div>

    <div class="flow-row" style="margin-top: 6px;">
      <div class="flow-card" style="border-left: 3px solid #3b82f6;">
        <strong>Classical CV Engine</strong>
        Contour tree, geometry rules, 0.5s emit
      </div>
      <div class="flow-card" style="border-left: 3px solid #10b981;">
        <strong>Cloud Gemini Flash</strong>
        3.8 Flash ➔ Fallbacks (Groq/OpenRouter)
      </div>
      <div class="flow-card" style="border-left: 3px solid #8b5cf6;">
        <strong>Local Ollama (Edge)</strong>
        Qwen3-VL + Thinking-Bypass Prefill
      </div>
    </div>

    <div class="flow-row" style="margin-top: 6px;">
      <div class="flow-arrow" style="width:100%; text-align:center;">⬇ Live Server-Sent Events (SSE) Stream ⬇</div>
    </div>

    <div class="flow-row">
      <div class="flow-card" style="background:#f8fafc; border-color:#cbd5e1; width:100%;">
        <strong>Sandboxed Live Preview (&lt;iframe&gt;) + Live Code Viewer</strong>
        Tailwind CSS CDN runtime • Origin isolation • Responsive Desktop / Tablet (768px) / Mobile (375px) viewports
      </div>
    </div>
  </div>

  <div class="footer-bar">
    <span>Wireframe to Web • Technical Documentation</span>
    <span>Page 1 of 4</span>
  </div>

  <!-- ==================== PAGE 2 ==================== -->
  <div class="page-break"></div>

  <h2>4. Deep Dive: The Three Generation Engines</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 18%;">Feature</th>
        <th style="width: 27%;">Classical CV Engine</th>
        <th style="width: 28%;">Cloud VLM (Gemini 3.8)</th>
        <th style="width: 27%;">Local Edge AI (Ollama)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Core Technology</strong></td>
        <td>OpenCV (Geometry & Contour Hierarchy)</td>
        <td>Gemini 3.8 Flash (Multimodal Transformer)</td>
        <td>Qwen3-VL:2B on Local GPU</td>
      </tr>
      <tr>
        <td><strong>Speed</strong></td>
        <td>⚡ <strong>~0.4s – 0.6s</strong></td>
        <td>⏱ ~3s – 6s streaming</td>
        <td>⚡ ~100 tokens/sec</td>
      </tr>
      <tr>
        <td><strong>Cost & Network</strong></td>
        <td><strong>$0.00 / Zero Network</strong></td>
        <td>Free tier / API Key dependent</td>
        <td><strong>$0.00 / 100% Offline</strong></td>
      </tr>
      <tr>
        <td><strong>Determinism</strong></td>
        <td>100% identical output every run</td>
        <td>Generative variance per attempt</td>
        <td>Low temperature generative</td>
      </tr>
      <tr>
        <td><strong>Copywriting</strong></td>
        <td>Semantic placeholders</td>
        <td>Rich, realistic product copy</td>
        <td>Creative copy from layout hint</td>
      </tr>
      <tr>
        <td><strong>Refinement</strong></td>
        <td>Non-conversational</td>
        <td>Full conversational chat ("make dark")</td>
        <td>Conversational multi-turn chat</td>
      </tr>
    </tbody>
  </table>

  <div class="callout callout-success">
    <div class="callout-title">The Edge AI Breakthrough: The Thinking-Bypass Prefill</div>
    <p style="margin:0;">By default, Qwen3-VL in Ollama routes its internal reasoning into <code>&lt;think&gt;...&lt;/think&gt;</code> tags, generating thousands of thinking tokens and causing client timeouts before writing HTML. We inject an assistant prefill message: <code>{"role": "assistant", "content": "&lt;think&gt;\\n&lt;/think&gt;\\n"}</code>. This immediately terminates reasoning mode and forces the model to emit HTML tokens directly into the stream starting on token #1 at ~100 t/s.</p>
  </div>

  <h2>5. Mathematics: Pinhole Perspective Rectification</h2>
  <div class="callout">
    <div class="callout-title">Vanishing Point Orthogonality Constraint (Zhang & He, 2007)</div>
    <p style="margin:0;">When photographed at an angle, opposite edges of a rectangular sheet converge toward two vanishing points (v₁, v₂) in the image plane. Modeling the smartphone as a pinhole camera with optical center C and intrinsic matrix K, the rays to v₁ and v₂ must be perpendicular in 3D Euclidean space: <strong>v₁ᵀ · K⁻ᵀ · K⁻¹ · v₂ = 0</strong>.</p>
  </div>

  <div class="grid-2" style="margin-top: 8px;">
    <div>
      <h3 style="margin-top:0;">Geometric Invariants</h3>
      <ul>
        <li><strong>Focal Length Solve:</strong> Assuming square pixels and centered principal point, this constraint solves for the camera focal length <em>f</em> directly from the 4 corners.</li>
        <li><strong>Homography Mapping:</strong> Recovers the sheet's true aspect ratio W/H to within <strong>0.1% mean error</strong> (versus 7.0% error from naive quadrilateral side measurement).</li>
        <li><strong>Perspective Warp:</strong> <code>cv2.warpPerspective</code> transforms the trapezoid into a flat rectangular document.</li>
      </ul>
    </div>
    <div>
      <h3 style="margin-top:0;">Image Cleaning & Thresholding</h3>
      <ul>
        <li><strong>Illumination Division:</strong> Divides out ambient lighting gradients and room shadows using a morphological background filter.</li>
        <li><strong>Adaptive Thresholding:</strong> Binarizes handwriting into crisp black strokes on pure white background.</li>
        <li><strong>Contour Filtering (<code>RETR_TREE</code>):</strong> Discards odd-depth hierarchy levels to isolate one contour per drawn shape, ignoring inner stroke double-edges.</li>
      </ul>
    </div>
  </div>

  <h2>6. Visual Wireframe Notation Guide</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 28%;">Wireframe Notation</th>
        <th style="width: 27%;">Semantic Interpretation</th>
        <th style="width: 45%;">Generated Tailwind Output</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Top horizontal bar</strong></td>
        <td>Navigation Header</td>
        <td><code>&lt;header class="flex justify-between items-center px-6 py-4 border-b"&gt;</code></td>
      </tr>
      <tr>
        <td><strong>Box with internal 'X'</strong></td>
        <td>Image Container</td>
        <td><code>&lt;img src="https://picsum.photos/seed/workspace/1200/800" class="rounded-xl object-cover"&gt;</code></td>
      </tr>
      <tr>
        <td><strong>Rounded box + text</strong></td>
        <td>Action Button</td>
        <td><code>&lt;button class="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg shadow"&gt;</code></td>
      </tr>
      <tr>
        <td><strong>Parallel horizontal lines</strong></td>
        <td>Body Text / Paragraphs</td>
        <td><code>&lt;p class="text-slate-600 leading-relaxed max-w-2xl text-base"&gt;</code></td>
      </tr>
      <tr>
        <td><strong>Heavier bold stroke</strong></td>
        <td>Section Heading</td>
        <td><code>&lt;h2 class="text-3xl font-extrabold tracking-tight text-slate-900"&gt;</code></td>
      </tr>
      <tr>
        <td><strong>Adjacent vertical boxes</strong></td>
        <td>Responsive Grid Cards</td>
        <td><code>&lt;div class="grid grid-cols-1 md:grid-cols-3 gap-6"&gt;</code></td>
      </tr>
      <tr>
        <td><strong>Small circle</strong></td>
        <td>Avatar / Badge</td>
        <td><code>&lt;img class="w-10 h-10 rounded-full border border-slate-200"&gt;</code></td>
      </tr>
    </tbody>
  </table>

  <div class="footer-bar">
    <span>Wireframe to Web • Technical Documentation</span>
    <span>Page 2 of 4</span>
  </div>

  <!-- ==================== PAGE 3 ==================== -->
  <div class="page-break"></div>

  <h2>7. Presentation Demo Script (Minute-by-Minute Walkthrough)</h2>
  <table>
    <thead>
      <tr>
        <th style="width: 14%;">Time</th>
        <th style="width: 26%;">Presenter Action</th>
        <th style="width: 60%;">What to Say & Point Out</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>0:00 – 0:30</strong></td>
        <td>Open <code>http://localhost:5173</code>. Open <strong>Guide</strong> modal.</td>
        <td><em>"Wireframe to Web converts raw hand-drawn sketches into live responsive Tailwind apps. We support standard UI conventions: boxes with an X are images, lines are text, and circles are avatars."</em></td>
      </tr>
      <tr>
        <td><strong>0:30 – 2:00</strong></td>
        <td>Select <strong>Classical CV</strong>. Pick <strong>SaaS Landing</strong> preset ➔ <strong>Generate Code</strong>.</td>
        <td><em>"Notice the speed: under 0.5s. <strong>Zero AI was used.</strong> This is pure computer vision running contour hierarchy analysis. Open the <strong>CV Pipeline</strong> tab to demonstrate the raw edges, binarized strokes, and detected bounding boxes."</em></td>
      </tr>
      <tr>
        <td><strong>2:00 – 3:30</strong></td>
        <td>Click <strong>Upload/Cam</strong> ➔ choose <code>sample-photo.jpg</code>.</td>
        <td><em>"Here is a synthetic tilted wireframe photo simulating camera perspective distortion and uneven lighting. Our pinhole camera model automatically locates the corners, recovers true sheet proportions, and unwarps it into a flat scan."</em></td>
      </tr>
      <tr>
        <td><strong>3:30 – 4:30</strong></td>
        <td>Switch to <strong>Gemini Flash</strong>. Generate SaaS Landing.</td>
        <td><em>"Now we switch to Cloud AI. Notice how Gemini crafts realistic copy, button states, and seeded Picsum imagery. Click the chip 'Switch to dark slate theme' to demonstrate live multi-turn conversational refinement."</em></td>
      </tr>
      <tr>
        <td><strong>4:30 – 5:30</strong></td>
        <td>Switch to <strong>Local Ollama</strong>. Pick <strong>Auth Modal</strong> preset.</td>
        <td><em>"This runs 100% offline on a local consumer GPU at ~100 tokens/sec. We solved the reasoning loop trap, and by feeding the classical CV outline hint to Ollama, it builds a complete sign-in card without internet."</em></td>
      </tr>
      <tr>
        <td><strong>5:30 – 6:00</strong></td>
        <td>Toggle Desktop, Tablet (768px), and Mobile (375px) viewports.</td>
        <td><em>"Every generated page is fully responsive. We can copy the code or export the HTML file with a single click."</em></td>
      </tr>
    </tbody>
  </table>

  <h2>8. Common Questions & Defense Against Cross-Questioning</h2>

  <div class="qa-box">
    <div class="qa-question"><span>Q1.</span> What are you innovating compared to existing tools?</div>
    <div class="qa-answer"><strong>Three distinct innovations:</strong> (1) <em>Hybrid Symbiosis</em>: Combining deterministic classical geometry with generative LLMs rather than treating AI as a black box. (2) <em>Pinhole Perspective Solver</em>: Recovering physical aspect ratios from phone photos with &lt;0.3% error. (3) <em>Edge Intelligence</em>: Achieving real-time (~100 t/s) offline local UI generation on standard consumer laptops with our reasoning-bypass prefill.</div>
  </div>

  <div class="qa-box">
    <div class="qa-question"><span>Q2.</span> What is the competitive advantage over v0.dev, Screenshot-to-Code, or ChatGPT?</div>
    <div class="qa-answer">v0 and ChatGPT are 100% cloud-dependent, cost API tokens, have high latency (10–30s), and distort when fed tilted camera photos. Our project works <strong>100% offline</strong>, provides a <strong>zero-cost 0.5s Classical engine</strong>, and rectifies skewed paper photos automatically.</div>
  </div>

  <div class="qa-box">
    <div class="qa-question"><span>Q3.</span> Why not use a Deep Learning object detector (like YOLO) for the classical engine?</div>
    <div class="qa-answer">YOLO requires thousands of manually labeled hand-drawn bounding boxes, heavy GPU memory weights (hundreds of megabytes), and longer inference times. Our OpenCV geometric heuristic pipeline runs in <strong>under 0.5s on pure CPU</strong>, has a <strong>0MB model footprint</strong>, and achieved an <strong>F1 score of 0.986</strong> on our benchmark.</div>
  </div>

  <div class="qa-box">
    <div class="qa-question"><span>Q4.</span> How do you prevent malicious code execution in the generated HTML?</div>
    <div class="qa-answer">The preview sandbox is rendered inside an origin-isolated <code>&lt;iframe sandbox="allow-scripts"&gt;</code> (without <code>allow-same-origin</code>). Pop-out export tabs use an opaque <code>blob:</code> URL instead of <code>about:blank</code>, preventing cross-window DOM traversal. On the client side, <code>sanitizeHtmlStream</code> strips markdown fences and outer document wrappers (<code>&lt;!DOCTYPE&gt;</code>, <code>&lt;html&gt;</code>, <code>&lt;head&gt;</code>, <code>&lt;body&gt;</code>); it does not strip <code>&lt;script&gt;</code> tags, so isolation relies on the iframe sandbox and opaque origin.</div>
  </div>

  <div class="footer-bar">
    <span>Wireframe to Web • Technical Documentation</span>
    <span>Page 3 of 4</span>
  </div>

  <!-- ==================== PAGE 4 ==================== -->
  <div class="page-break"></div>

  <h2>9. Empirical Benchmarks & Evaluation Results</h2>
  <p>Evaluated on a held-out test split of 30 programmatic sketches with simulated camera noise, tilt, and lighting gradients (matched at IoU &ge; 0.5):</p>

  <table>
    <thead>
      <tr>
        <th style="width: 32%;">Pipeline Stage / Ablation</th>
        <th style="width: 14%; text-align:right;">F1 Score</th>
        <th style="width: 14%; text-align:right;">Mean IoU</th>
        <th style="width: 40%;">Key Engineering Takeaway</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Flat Digital Sketch (Baseline)</strong></td>
        <td style="text-align:right;"><strong>1.000</strong></td>
        <td style="text-align:right;">0.963</td>
        <td>Perfect geometric detection on clean strokes</td>
      </tr>
      <tr>
        <td><strong>Photograph + Full Pipeline (Pinhole Rectified)</strong></td>
        <td style="text-align:right;"><strong>0.986</strong></td>
        <td style="text-align:right;">0.907</td>
        <td>Near-perfect detection on tilted camera photos</td>
      </tr>
      <tr>
        <td><strong>Photograph (Without Perspective Correction)</strong></td>
        <td style="text-align:right;">0.674</td>
        <td style="text-align:right;">0.909</td>
        <td><strong>Perspective unwarping is worth +31.2 F1 points!</strong></td>
      </tr>
      <tr>
        <td><strong>Photograph + Morphological Closing</strong></td>
        <td style="text-align:right;">0.965</td>
        <td style="text-align:right;">0.798</td>
        <td>Closing degraded thin ink strokes; disabled by default</td>
      </tr>
    </tbody>
  </table>

  <h2>10. Presenter Quick-Revision Cheat-Sheet</h2>
  <div class="callout callout-warning">
    <div class="callout-title">Presenter Emergency Card (Keep in Front of You During Presentation)</div>
    <ul>
      <li><strong>Port 5173:</strong> Frontend (React + Vite) | <strong>Port 8000:</strong> Backend (FastAPI SSE) | <strong>Port 11434:</strong> Ollama Daemon.</li>
      <li><strong>One-Click Launcher:</strong> <code>start.bat</code> starts both servers and opens the browser automatically.</li>
      <li><strong>Top 3 Numbers to State:</strong> <code>~0.5s</code> CV speed, <code>0.1%</code> perspective accuracy, <code>~100 tok/sec</code> local GPU speed.</li>
      <li><strong>If Venue WiFi Fails:</strong> Switch the UI dropdown to <strong>Classical CV</strong> or <strong>Local Ollama</strong>. The demo continues 100% offline without missing a beat!</li>
    </ul>
  </div>

  <h2>11. Technical Glossary & Keyword Reference</h2>
  <div class="grid-2">
    <div>
      <p><strong>Homography (H):</strong> A 3&times;3 projective transformation matrix that maps coordinates between two planar projections.</p>
      <p><strong>Pinhole Camera Model:</strong> An optical model describing the projective mapping between 3D Euclidean coordinates and a 2D image plane.</p>
      <p><strong>Vanishing Points (v₁, v₂):</strong> Points in an image where projected parallel lines in 3D space appear to intersect.</p>
      <p><strong>Server-Sent Events (SSE):</strong> Persistent one-way HTTP streaming protocol delivering token chunks with low latency.</p>
    </div>
    <div>
      <p><strong>Contour Hierarchy (<code>RETR_TREE</code>):</strong> OpenCV's tree structure representing parent-child spatial containment of drawn shapes.</p>
      <p><strong>Intersection over Union (IoU):</strong> Metric assessing bounding box overlap accuracy (Area of Overlap / Area of Union).</p>
      <p><strong>Reasoning Bypass:</strong> Prefilling <code>&lt;think&gt;&lt;/think&gt;</code> into assistant prompt to prevent local LLM token exhaustion.</p>
      <p><strong>Tailwind CSS:</strong> Utility-first atomic CSS framework facilitating direct responsive styling in markup.</p>
    </div>
  </div>

  <div class="footer-bar">
    <span>Wireframe to Web • Technical Documentation</span>
    <span>Page 4 of 4</span>
  </div>

</body>
</html>
"""

import shutil
import tempfile

base_dir = os.path.dirname(os.path.abspath(__file__))
html_path = os.path.join(base_dir, "documentation.html")
pdf_path = os.path.join(base_dir, "Wireframe_to_Web_Documentation.pdf")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

def find_browser():
    for name in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None

browser_path = find_browser()
if not browser_path:
    raise RuntimeError("No Chromium-based browser (Edge/Chrome) found to render PDF.")

temp_pdf = os.path.join(tempfile.gettempdir(), f"wireframe_doc_{int(time.time())}.pdf")
cmd = [
    browser_path,
    "--headless",
    "--no-sandbox",
    "--disable-gpu",
    "--no-pdf-header-footer",
    "--run-all-compositor-stages-before-draw",
    f"--print-to-pdf={temp_pdf}",
    html_path,
]

print("Rendering 4-page PDF via headless browser...")
res = subprocess.run(cmd, capture_output=True, text=True)
time.sleep(2)

if os.path.exists(temp_pdf) and os.path.getsize(temp_pdf) > 0:
    shutil.copy2(temp_pdf, pdf_path)
    try:
        os.remove(temp_pdf)
    except OSError:
        pass
    size_kb = os.path.getsize(pdf_path) / 1024
    print(f"SUCCESS! Clean PDF generated at: {pdf_path} ({size_kb:.1f} KB)")
else:
    print("FAILED: PDF not found. Output:", res.stderr)
