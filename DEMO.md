# Presenting Wireframe to Web

A walkthrough that shows each part of the project working, in about six
minutes, with what to say and what to avoid.

## Before you start

1. Double-click `start.bat`. Two console windows open (API and frontend) and
   the browser opens at http://localhost:5173. Leave the consoles open.
2. Look at the three engine dots in the header:
   - **Classical CV** is always green. It needs nothing.
   - **Gemini Flash** green means a key is set. It does not mean quota is left.
   - **Local Ollama** green means the Ollama app is running with a vision model.
     If it is red, start Ollama and reload the page.
3. Do one cloud generation as a warm-up, so you know the cloud is answering
   today. If it shows an error card, present with Classical CV and Ollama.

**Cloud budget.** The free Gemini tier is 20 requests a day per model. The
fallback chain spreads that over several fallback models, but rehearsing uses the same
allowance as presenting. Rehearse on Classical CV, which is free and instant.

## The walkthrough

### 1. The idea (30 seconds)

"Draw a page layout by hand, get working HTML. Three different ways of reading
the drawing, so you can compare them."

Click **Guide** to show the notation: a box with an X is an image, lines are
text, a heavier line is a heading, a small circle is an avatar.

### 2. Classical computer vision (90 seconds)

1. Select **Classical CV**.
2. Click the **SaaS Landing** preset, then **Generate Code**.
   The page appears in under a second.
3. Say: "No AI model was involved. This is contour detection and geometry."
4. Open the **CV Pipeline** tab and scroll: edges, binarised strokes, and each
   detected element boxed in a colour per kind.
5. Click **Pricing Matrix** and generate: three plans with prices and feature
   lists. Then **Auth Modal**: a sign-in form. Point out that the engine worked
   out which box is the submit button from its position.

### 3. A photo of paper (90 seconds)

1. Click **Upload/Cam** and choose `sample-photo.jpg` from the project folder.
2. The dialog reports "Page detected: flattened to a rectangle and cleaned".
   Use **Show original** to flip between the photo and the cleaned sketch.
3. Click **Generate from This Sketch**, then open **CV Pipeline**.
4. This is the strongest slide: the tilted photo, the green outline found
   around the sheet, the sheet flattened square, then the detections.
5. Say: "The sheet's true proportions are recovered from its four corners
   using a pinhole camera model. Measuring the sides is off by 7% on average
   and 23% at worst; this is within 0.3%."

### 4. The cloud model (60 seconds)

1. Select **Gemini Flash**, pick **SaaS Landing**, generate.
2. The page streams in. It is more polished than the classical one: the model
   writes its own copy and adds design touches.
3. Click the **Switch to dark slate theme** chip. The same page comes back dark.
4. Say: "The model is better at design. The classical pipeline is better at
   doing exactly what was drawn, every time, in half a second, offline."

### 5. The local model (60 seconds, optional)

1. Select **Local Ollama**, pick **Auth Modal**, generate. About 25 seconds.
2. Say: "This runs on the laptop's GPU with no internet. On its own this model
   turns the form into two buttons. It gets it right because the classical
   detector tells it what it is looking at."

### 6. The numbers (60 seconds)

From `backend/eval/results.md`, on 30 held-out sketches:

| | F1 |
|---|---:|
| Flat sketch | 1.000 |
| Photograph, full pipeline | 0.986 |
| Photograph, no perspective correction | 0.674 |

"Perspective correction is worth 31 points. Two cleanup steps I expected to
help were measured to hurt, so they are switched off."

## Things that will go wrong if you let them

- **Uploading a real photograph of something else.** It is refused in about two
  seconds with "too detailed to be a wireframe". That is correct behaviour and
  worth showing once on purpose, not by accident.
- **A sketch drawn sideways.** Rotated input is not supported.
- **Refining with Classical CV selected.** It cannot rewrite a page from an
  instruction, and says so. Switch to Gemini or Ollama first.
- **Running out of cloud quota mid-demo.** The error card names every model
  tried. Switch engine and carry on.

## If asked

- **"Is the evaluation real?"** The dataset is synthetic: sketches are drawn by
  a program, so every label is exact, and photographed by a simulated camera.
  It has no shadows, creases or real handwriting. Scores on real photos will
  be lower and have not been measured.
- **"Why not just use the AI model?"** It needs a network, costs quota, takes
  5 to 60 seconds, and gives a different page each time. The classical engine
  needs none of that. The local model shows they are complementary.
- **"What does the classical engine get wrong?"** Lines that touch a box in
  more than a simple way, sketches drawn very small on a large canvas, and
  anything it has no notation for.
