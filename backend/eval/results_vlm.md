# Classical pipeline vs vision-language model

Element-count agreement on 6 photographed sketches from the test split (0 excluded for provider failures).

> **Which photos this was measured on.** These numbers are from commit
> `e4c13bc`: the same six sketches, but an earlier render of their photographs
> and an earlier version of the classical pipeline. The dataset has since been
> re-rendered with a pinhole camera and the binarisation fixed, both of which
> improved the classical side (see `results.md`). Re-running this comparison on
> the current photographs was attempted on 13 October 2026 and every call
> failed with 503/504 from the provider, so the table below was kept rather
> than replaced with nothing. `python -m eval.vlm_baseline` regenerates it.

## Read this before the numbers

This table measures **literal fidelity to the sketch**: does the output contain the same number of each element as was drawn. That is the classical pipeline's entire job, and it is *not* the model's.

- The model is prompted to write realistic copy and to produce a polished page. Merging three sketched lines into one paragraph, or adding a footer, is the model doing what it was asked - and it counts as error here.
- The model returns HTML without coordinates, so nothing about *where* it put things can be scored. The IoU results in `results.md` have no equivalent for it.
- Counts for the model come from regular expressions over its markup (`rounded-full` for an avatar, for instance), which over- and under-count.

So a large gap below does not mean the classical pipeline produces a better web page. It means it is more **faithful and predictable**, which is a different property, and the one worth claiming.

| Sample | GT elements | Classical count error | VLM count error | VLM output chars |
|---|---:|---:|---:|---:|
| sketch_010 | 17 | 2 | 12 | 6784 |
| sketch_011 | 20 | 0 | 10 | 7242 |
| sketch_012 | 18 | 4 | 12 | 7070 |
| sketch_013 | 23 | 0 | 12 | 8417 |
| sketch_014 | 20 | 2 | 8 | 8680 |
| sketch_015 | 23 | 0 | 15 | 6860 |

### Classical pipeline, summed

| Class | Ground truth | Reported | Error |
|---|---:|---:|---:|
| nav | 6 | 6 | +0 |
| heading | 12 | 9 | -3 |
| text | 53 | 56 | +3 |
| button | 14 | 13 | -1 |
| input | 5 | 6 | +1 |
| image | 4 | 4 | +0 |
| card | 15 | 15 | +0 |
| avatar | 12 | 12 | +0 |
| **total** | **121** | **121** | **8 (7% of elements)** |

### Vision-language model, summed

| Class | Ground truth | Reported | Error |
|---|---:|---:|---:|
| nav | 6 | 6 | +0 |
| heading | 12 | 6 | -6 |
| text | 53 | 23 | -30 |
| button | 14 | 6 | -8 |
| input | 5 | 4 | -1 |
| image | 4 | 4 | +0 |
| card | 15 | 34 | +19 |
| avatar | 12 | 17 | +5 |
| **total** | **121** | **100** | **69 (57% of elements)** |

