# Detection results

Classical pipeline on the **test** split: 30 labelled sketches, matched at IoU >= 0.5. The detector was developed against the separate dev split; nothing was fitted to this one.

## Ablation

| Pipeline | Precision | Recall | F1 | mean IoU |
|---|---:|---:|---:|---:|
| Flat sketch, full pipeline | 1.000 | 1.000 | 1.000 | 0.885 |
| Photo, full pipeline | 0.886 | 0.886 | 0.886 | 0.793 |
| Photo, no perspective correction | 0.596 | 0.596 | 0.596 | 0.885 |
| Photo, Otsu instead of adaptive threshold | 0.900 | 0.900 | 0.900 | 0.792 |
| Photo, no morphological closing | 0.957 | 0.957 | 0.957 | 0.891 |
| Photo, no median denoise | 0.886 | 0.886 | 0.886 | 0.793 |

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
| heading | 60 | 40 | 0 | 20 | 1.000 | 0.667 | 0.800 |
| text | 284 | 239 | 65 | 45 | 0.786 | 0.842 | 0.813 |
| button | 72 | 65 | 0 | 7 | 1.000 | 0.903 | 0.949 |
| input | 24 | 24 | 7 | 0 | 0.774 | 1.000 | 0.873 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.886** | **0.886** | **0.886** |

## Photo, no perspective correction

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 20 | 0 | 10 | 1.000 | 0.667 | 0.800 |
| heading | 60 | 2 | 2 | 58 | 0.500 | 0.033 | 0.062 |
| text | 284 | 115 | 8 | 169 | 0.935 | 0.405 | 0.565 |
| button | 72 | 72 | 3 | 0 | 0.960 | 1.000 | 0.980 |
| input | 24 | 23 | 227 | 1 | 0.092 | 0.958 | 0.168 |
| image | 18 | 4 | 0 | 14 | 1.000 | 0.222 | 0.364 |
| card | 81 | 81 | 14 | 0 | 0.853 | 1.000 | 0.920 |
| avatar | 60 | 58 | 0 | 2 | 1.000 | 0.967 | 0.983 |
| **overall** | | | | | **0.596** | **0.596** | **0.596** |

## Photo, Otsu instead of adaptive threshold

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 52 | 0 | 8 | 1.000 | 0.867 | 0.929 |
| text | 284 | 236 | 56 | 48 | 0.808 | 0.831 | 0.819 |
| button | 72 | 65 | 0 | 7 | 1.000 | 0.903 | 0.949 |
| input | 24 | 24 | 7 | 0 | 0.774 | 1.000 | 0.873 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.900** | **0.900** | **0.900** |

## Photo, no morphological closing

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

## Photo, no median denoise

| Class | GT | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| nav | 30 | 30 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| heading | 60 | 40 | 0 | 20 | 1.000 | 0.667 | 0.800 |
| text | 284 | 239 | 65 | 45 | 0.786 | 0.842 | 0.813 |
| button | 72 | 65 | 0 | 7 | 1.000 | 0.903 | 0.949 |
| input | 24 | 24 | 7 | 0 | 0.774 | 1.000 | 0.873 |
| image | 18 | 18 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| card | 81 | 81 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| avatar | 60 | 60 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| **overall** | | | | | **0.886** | **0.886** | **0.886** |

## Confusion for the flat condition

What the detector produced where it missed a labelled element.

| Ground truth | Predicted | Count |
|---|---|---:|
