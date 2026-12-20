### ML-DSA-44

![ML-DSA-44 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 624 and 13343, 15, 84. Goal fast: mldsa-native 199 and 3174, 53, 88.](mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 108.31 | 164.08 | 623.59 | 13343.38 | 111.67 | 11.23 | 0.00 | 3.79 | 84.02 |
| `fast` | mldsa-native | 66.70 | 91.98 | 199.37 | 3173.95 | 70.01 | 49.24 | 0.00 | 3.80 | 88.06 |

### ML-DSA-65

![ML-DSA-65 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1142 and 25046, 19, 91. Goal fast: mldsa-native 312 and 4843, 79, 96.](mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 185.33 | 249.78 | 1141.73 | 25046.11 | 187.48 | 13.08 | 0.00 | 5.85 | 90.84 |
| `fast` | mldsa-native | 113.03 | 142.60 | 312.13 | 4842.89 | 113.85 | 73.27 | 0.00 | 5.86 | 96.19 |

### ML-DSA-87

![ML-DSA-87 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1494 and 31361, 23, 82. Goal fast: mldsa-native 380 and 4767, 118, 87.](mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 326.47 | 415.47 | 1494.12 | 31361.21 | 325.16 | 15.30 | 0.00 | 7.32 | 82.42 |
| `fast` | mldsa-native | 181.12 | 221.08 | 380.17 | 4767.05 | 179.78 | 110.37 | 0.00 | 7.33 | 87.09 |

### ML-KEM-512

![ML-KEM-512 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 27 and 29, 18, 69.](mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 18.796 / 20.422 | 20.863 / 22.415 | 27.472 / 29.122 | 17.68 | 0.00 | 0.00 | 68.92 |

### ML-KEM-768

![ML-KEM-768 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 42 and 46, 24, 50.](mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 30.699 / 34.640 | 32.313 / 36.305 | 41.872 / 45.909 | 24.30 | 0.00 | 0.00 | 50.47 |

### ML-KEM-1024

![ML-KEM-1024 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 59 and 63, 31, 53.](mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 43.376 / 49.466 | 46.170 / 50.660 | 58.738 / 63.274 | 30.87 | 0.00 | 0.00 | 53.03 |
