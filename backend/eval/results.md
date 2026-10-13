# Detection results

Classical pipeline on the **test** split: 30 labelled sketches, matched at IoU >= 0.5. The detector was developed against the separate dev split; nothing was fitted to this one.

## Ablation

| Pipeline | Precision | Recall | F1 | mean IoU |
|---|---:|---:|---:|---:|
| Flat sketch, full pipeline | 1.000 | 1.000 | 1.000 | 0.963 |
| Photo, full pipeline | 0.951 | 0.951 | 0.951 | 0.890 |
| Photo, no perspective correction | 0.595 | 0.595 | 0.595 | 0.934 |
| Photo, Otsu instead of adaptive threshold | 0.973 | 0.973 | 0.973 | 0.891 |
| Photo, plus 3x3 median denoise | 0.957 | 0.957 | 0.957 | 0.891 |
| Photo, plus morphological closing of the ink | 0.881 | 0.881 | 0.881 | 0.792 |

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
| heading | 60 | 38 | 0 | 22 | 1.000 | 0.633 | 0.776 |
| text | 284 | 284 | 22 | 0 | 0.928 | 1.000 | 0.963 |
| button | 72 | 65 | 2 | 7 | 0.970 | 0.903 | 0.935 |
| input | 24 | 24 | 7 | 0 | 0.774 | 1.000 | 0.873 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 58 | 0 | 2 | 1.000 | 0.967 | 0.983 |
| **overall** | | | | | **0.951** | **0.951** | **0.951** |

## Photo, no perspective correction

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 20 | 0 | 10 | 1.000 | 0.667 | 0.800 |
| heading | 60 | 2 | 2 | 58 | 0.500 | 0.033 | 0.062 |
| text | 284 | 115 | 6 | 169 | 0.950 | 0.405 | 0.568 |
| button | 72 | 72 | 4 | 0 | 0.947 | 1.000 | 0.973 |
| input | 24 | 23 | 229 | 1 | 0.091 | 0.958 | 0.167 |
| image | 18 | 4 | 0 | 14 | 1.000 | 0.222 | 0.364 |
| card | 81 | 81 | 14 | 0 | 0.853 | 1.000 | 0.920 |
| avatar | 60 | 57 | 0 | 3 | 1.000 | 0.950 | 0.974 |
| **overall** | | | | | **0.595** | **0.595** | **0.595** |

## Photo, Otsu instead of adaptive threshold

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 51 | 0 | 9 | 1.000 | 0.850 | 0.919 |
| text | 284 | 284 | 9 | 0 | 0.969 | 1.000 | 0.984 |
| button | 72 | 65 | 1 | 7 | 0.985 | 0.903 | 0.942 |
| input | 24 | 24 | 7 | 0 | 0.774 | 1.000 | 0.873 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 59 | 0 | 1 | 1.000 | 0.983 | 0.992 |
| **overall** | | | | | **0.973** | **0.973** | **0.973** |

## Photo, plus 3x3 median denoise

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 40 | 0 | 20 | 1.000 | 0.667 | 0.800 |
| text | 284 | 284 | 20 | 0 | 0.934 | 1.000 | 0.966 |
| button | 72 | 65 | 0 | 7 | 1.000 | 0.903 | 0.949 |
| input | 24 | 24 | 7 | 0 | 0.774 | 1.000 | 0.873 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.957** | **0.957** | **0.957** |

## Photo, plus morphological closing of the ink

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 38 | 0 | 22 | 1.000 | 0.633 | 0.776 |
| text | 284 | 240 | 66 | 44 | 0.784 | 0.845 | 0.814 |
| button | 72 | 65 | 2 | 7 | 0.970 | 0.903 | 0.935 |
| input | 24 | 24 | 7 | 0 | 0.774 | 1.000 | 0.873 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 58 | 0 | 2 | 1.000 | 0.967 | 0.983 |
| **overall** | | | | | **0.881** | **0.881** | **0.881** |

## Confusion for the flat condition

What the detector produced where it missed a labelled element.

| Ground truth | Predicted | Count |
|---|---|---:|
