### ML-DSA-44

![ML-DSA-44 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 650 and 14474, 15, 84. Goal fast: mldsa-native 203 and 3197, 53, 88.](mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 113.24 | 164.21 | 649.96 | 14473.74 | 114.69 | 11.25 | 0.00 | 3.79 | 84.02 |
| `fast` | mldsa-native | 66.99 | 92.17 | 203.41 | 3197.35 | 71.36 | 49.23 | 0.00 | 3.80 | 88.06 |

### ML-DSA-65

![ML-DSA-65 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1163 and 25215, 19, 91. Goal fast: mldsa-native 322 and 5054, 79, 96.](mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 187.02 | 250.27 | 1162.59 | 25214.79 | 195.50 | 13.06 | 0.00 | 5.85 | 90.84 |
| `fast` | mldsa-native | 125.61 | 142.90 | 322.35 | 5053.54 | 117.36 | 73.26 | 0.00 | 5.86 | 96.19 |

### ML-DSA-87

![ML-DSA-87 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1600 and 34037, 23, 82. Goal fast: mldsa-native 390 and 4807, 118, 87.](mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 336.33 | 414.90 | 1600.15 | 34036.98 | 342.86 | 15.30 | 0.00 | 7.32 | 82.42 |
| `fast` | mldsa-native | 183.49 | 220.45 | 389.70 | 4807.06 | 183.33 | 110.37 | 0.00 | 7.33 | 87.09 |

### ML-KEM-512

![ML-KEM-512 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 28 and 32, 18, 69.](mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 19.073 / 20.640 | 21.089 / 22.530 | 28.010 / 31.852 | 17.70 | 0.00 | 0.00 | 68.92 |

### ML-KEM-768

![ML-KEM-768 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 43 and 46, 24, 50.](mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 31.574 / 34.731 | 33.917 / 36.383 | 43.448 / 46.053 | 24.32 | 0.00 | 0.00 | 50.47 |

### ML-KEM-1024

![ML-KEM-1024 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 60 and 64, 31, 53.](mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 43.394 / 49.550 | 46.278 / 50.810 | 59.591 / 63.733 | 30.88 | 0.00 | 0.00 | 53.06 |
