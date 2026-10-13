# Detection results

Classical pipeline on the **test** split: 30 labelled sketches, matched at IoU >= 0.5. The detector was developed against the separate dev split; nothing was fitted to this one.

## Ablation

| Pipeline | Precision | Recall | F1 | mean IoU |
|---|---:|---:|---:|---:|
| Flat sketch, full pipeline | 1.000 | 1.000 | 1.000 | 0.963 |
| Photo, full pipeline | 0.986 | 0.986 | 0.986 | 0.907 |
| Photo, no perspective correction | 0.665 | 0.684 | 0.674 | 0.909 |
| Photo, Otsu instead of adaptive threshold | 0.994 | 0.994 | 0.994 | 0.908 |
| Photo, plus 3x3 median denoise | 0.987 | 0.987 | 0.987 | 0.907 |
| Photo, plus morphological closing of the ink | 0.965 | 0.965 | 0.965 | 0.798 |

## Flat sketch, full pipeline

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| text | 284 | 284 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| button | 72 | 72 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| input | 24 | 24 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **1.000** | **1.000** | **1.000** |

## Photo, full pipeline

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 51 | 0 | 9 | 1.000 | 0.850 | 0.919 |
| text | 284 | 284 | 9 | 0 | 0.969 | 1.000 | 0.984 |
| button | 72 | 72 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| input | 24 | 24 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.986** | **0.986** | **0.986** |

## Photo, no perspective correction

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 11 | 0 | 19 | 1.000 | 0.367 | 0.537 |
| heading | 60 | 3 | 13 | 57 | 0.188 | 0.050 | 0.079 |
| text | 284 | 177 | 10 | 107 | 0.947 | 0.623 | 0.752 |
| button | 72 | 72 | 11 | 0 | 0.867 | 1.000 | 0.929 |
| input | 24 | 18 | 158 | 6 | 0.102 | 0.750 | 0.180 |
| image | 18 | 8 | 0 | 10 | 1.000 | 0.444 | 0.615 |
| card | 81 | 81 | 19 | 0 | 0.810 | 1.000 | 0.895 |
| avatar | 60 | 60 | 6 | 0 | 0.909 | 1.000 | 0.952 |
| **overall** | | | | | **0.665** | **0.684** | **0.674** |

## Photo, Otsu instead of adaptive threshold

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 56 | 0 | 4 | 1.000 | 0.933 | 0.966 |
| text | 284 | 284 | 4 | 0 | 0.986 | 1.000 | 0.993 |
| button | 72 | 72 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| input | 24 | 24 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.994** | **0.994** | **0.994** |

## Photo, plus 3x3 median denoise

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 52 | 0 | 8 | 1.000 | 0.867 | 0.929 |
| text | 284 | 284 | 8 | 0 | 0.973 | 1.000 | 0.986 |
| button | 72 | 72 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| input | 24 | 24 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.987** | **0.987** | **0.987** |

## Photo, plus morphological closing of the ink

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 51 | 0 | 9 | 1.000 | 0.850 | 0.919 |
| text | 284 | 271 | 22 | 13 | 0.925 | 0.954 | 0.939 |
| button | 72 | 72 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| input | 24 | 24 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.965** | **0.965** | **0.965** |

## Confusion for the flat condition

What the detector produced where it missed a labelled element.

| Ground truth | Predicted | Count |
|---|---|---:|

## Aspect ratio recovery

The sheet was found in 30 of 30 photographs. Its true width / height is 1.000; the error is the absolute difference from that.

| Estimate | Mean error | 95th percentile | Worst |
|---|---:|---:|---:|
| Side lengths of the quadrilateral | 0.070 | 0.192 | 0.234 |
| Pinhole model (used by the pipeline) | 0.001 | 0.002 | 0.003 |
