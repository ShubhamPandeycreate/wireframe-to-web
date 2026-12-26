# Wireframe to Web

Turns a hand-drawn page layout into HTML styled with Tailwind CSS. Draw on the
canvas or upload a photo of a sketch on paper, and the page appears in a live
preview as it is generated.

Three engines can read the same sketch:

| Engine | How it works | Needs |
|---|---|---|
| Classical CV | OpenCV contours and geometry, about half a second, same page every time | nothing |
| Cloud | Gemini Flash, then other Gemini models, Groq and OpenRouter if it fails | an API key |
| Local | a vision model in Ollama, helped by the classical engine's reading of the layout | Ollama |

The cloud and local engines also take follow-up requests such as "make it dark"
or "add a pricing card".

## Running it

You need Python 3.11+ and Node.js 18+.

On Windows, double-click `start.bat`. The first run installs everything and
creates `backend/.env`; after that it starts both servers and opens the browser.

By hand:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173. `sample-photo.jpg` is a tilted sketch to try
the upload with.

The classical engine works straight away. For the cloud engine, put a
`GEMINI_API_KEY` in `backend/.env` (free from https://aistudio.google.com/apikey).
With no cloud key set, the cloud engine returns the same demo page for every
sketch and the header shows "Demo Mode". For the local engine, run
`ollama pull qwen3-vl:2b`.

The backend has no login or rate limiting, so run it on your own machine only.
The commands above listen on `127.0.0.1`. Starting it with `python -m app.main`
uses `HOST`, which is `0.0.0.0` unless you change it.

## Drawing a sketch

| Draw | Get |
|---|---|
| Wide bar at the top | navigation bar |
| Box with an X inside | image |
| Horizontal line | text |
| Heavier line | heading |
| Small box | button |
| Very wide, short box | input field |
| Small circle | avatar |
| Box around other shapes | card |

Cards side by side become a grid, a picture beside lines becomes two columns,
and a box of stacked fields becomes a form with the last one as its button.

## How it works

```
sketch or photo
   -> React frontend
   -> POST /api/generate on the FastAPI backend
   -> classical, cloud or local engine
   -> HTML streamed back over server-sent events
   -> sandboxed iframe preview
```

### Paper photos

Photos are cleaned up before any engine sees them (`services/preprocess.py`).
The largest four-cornered outline is taken as the sheet, flattened with a
perspective transform, evened out for lighting, and thresholded to black strokes
on white. If no sheet is found, the photo is still cleaned.

The far edge of a tilted sheet looks shorter than it is, so measuring its sides
gives the wrong proportions. The code recovers them from the four corners with a
pinhole camera model instead (Zhang and He, 2007).

### Classical engine

`services/detect.py` finds shapes with `findContours`, sorts them into the types
above by size, proportion and nesting, and `services/emit.py` writes the HTML.
The **CV Pipeline** tab shows every step as an image.

### Cloud engine

Models are tried in order until one answers: `GEMINI_MODEL`, each entry in
`GEMINI_FALLBACK_MODEL`, then Groq and OpenRouter if their keys are set. Gemini's
free tier allows 20 requests a day per model. Groq has no model that reads
images, so it gets the classical engine's description of the sketch in words.

A fallback starts only if nothing has reached the browser yet. Otherwise the
error is shown and the partial page is kept.

### Local engine

`OLLAMA_MODEL` chooses the model. If it isn't installed, the app uses a
qwen2.5 vision model if there is one, then any other vision model it finds.

## Results

Measured on 30 generated test sketches, with a detection counted as correct at
IoU 0.5 or above. Each sketch was also "photographed" by a simulated camera with
tilt, uneven light and noise. Full tables are in
[`backend/eval/results.md`](backend/eval/results.md).

| Pipeline | F1 | Mean IoU |
|---|---:|---:|
| Flat sketch | 1.000 | 0.963 |
| Photo, full pipeline | 0.986 | 0.907 |
| Photo, no perspective correction | 0.674 | 0.909 |
| Photo, Otsu instead of adaptive threshold | 0.994 | 0.908 |
| Photo, plus 3x3 median denoise | 0.987 | 0.907 |
| Photo, plus closing gaps in the ink | 0.965 | 0.798 |

- Without perspective correction, F1 drops from 0.986 to 0.674.
- The pinhole model gets the sheet's proportions within 0.3% on every photo.
  Measuring the sides is off by 7% on average and 23% at worst.
- Otsu scores slightly higher here, but these photos have no shadows. The
  adaptive threshold is kept because it is meant for them.
- Denoising and closing are off by default. Denoising broke up the thin lines of
  a real sketch, and closing lowers both scores.

On 6 photographed sketches, the classical engine's element counts were off by 7%
and the vision model's by 57%. The model is asked to write a polished page, so it
merges and adds things on purpose: the numbers show which one follows the sketch
more closely, not which page is better. They come from an earlier version of the
test photos ([details](backend/eval/results_vlm.md)).

To run the evaluation again:

```bash
cd backend
python -m eval.generate_dataset
python -m eval.evaluate
python -m eval.vlm_baseline --count 6
```

## Limits

- The test sketches are generated, with clean strokes and no shadows or creases.
  Real photos will score lower, and that hasn't been measured.
- Lens distortion and cropped photos make the proportion estimate less accurate.
- Sideways sketches aren't read, and neither are very small ones on a large
  canvas.
- Strokes that overlap in a tangle are read as one shape.
- A wide button looks the same as an input field. It is only read as a button
  when it is the last field in a form.

## Tests

```bash
cd backend
python -m unittest discover -s tests -t .
```

```bash
cd frontend
npm test
```

## Structure

```
backend/app/        API routes, settings and the three engines (services/)
backend/eval/       test sketch generator, scoring and results
backend/tests/      backend tests
frontend/src/       canvas, upload, preview, code view and chat
start.bat           Windows launcher
```

## Team

A three-person student project, split into frontend and canvas, backend and AI
engines, and preview and refinement.

[MIT License](LICENSE)
