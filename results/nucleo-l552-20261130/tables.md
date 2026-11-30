### ML-DSA-44

![ML-DSA-44 on the STM32L552 (Cortex-M33, 110 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: pqm4 123 and 2514, 8.8, 33; mldsa-native 131 and 2789, 15, 12; stm32pqc 121 and 2539, 16, 17; wolfssl 128 and 2718, 26, 16. Goal smallcode: wolfssl 177 and 3800, 26, 14. Goal balanced: wolfssl 70 and 1182, 42, 17; stm32pqc 106 and 2122, 35, 17. Goal fast: pqm4 41 and 648, 48, 28; wolfssl 50 and 701, 61, 25; mldsa-native 75 and 1183, 53, 12.](mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 2.15 | 4.14 | 13.51 | 276.51 | 3.32 | 4.98 | 0.00 | 3.80 | 33.11 |
| `smallram` | mldsa-native | 2.48 | 3.89 | 14.44 | 306.81 | 2.59 | 10.94 | 0.00 | 3.79 | 11.77 |
| `smallram` | stm32pqc | 2.03 | 3.84 | 13.35 | 279.24 | 2.26 | 1.09 | 0.00 | 14.88 | 17.16 |
| `smallram` | wolfssl | 2.25 | 3.72 | 14.03 | 298.99 | 2.35 | 1.73 | 15.16 | 8.89 | 16.43 |
| `smallcode` | wolfssl | 3.44 | 4.98 | 19.46 | 418.05 | 3.49 | 1.59 | 15.16 | 8.89 | 13.60 |
| `balanced` | wolfssl | 2.24 | 3.30 | 7.65 | 130.07 | 2.35 | 1.76 | 31.16 | 8.89 | 16.97 |
| `balanced` | stm32pqc | 2.04 | 3.57 | 11.62 | 233.39 | 2.26 | 1.11 | 0.00 | 33.88 | 17.30 |
| `fast` | pqm4 | 1.68 | 2.11 | 4.53 | 71.28 | 1.70 | 44.66 | 0.00 | 3.80 | 28.30 |
| `fast` | wolfssl | 2.11 | 2.84 | 5.45 | 77.06 | 2.05 | 2.71 | 49.00 | 8.89 | 25.14 |
| `fast` | mldsa-native | 2.54 | 3.82 | 8.20 | 130.16 | 2.65 | 48.88 | 0.00 | 3.79 | 12.02 |

### ML-DSA-65

![ML-DSA-65 on the STM32L552 (Cortex-M33, 110 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: pqm4 238 and 4909, 12, 33; mldsa-native 242 and 5265, 19, 11; stm32pqc 218 and 4640, 22, 17; wolfssl 248 and 5424, 31, 16. Goal smallcode: wolfssl 347 and 7639, 31, 14. Goal balanced: wolfssl 112 and 1844, 61, 17; stm32pqc 193 and 4028, 49, 17. Goal fast: pqm4 65 and 985, 74, 28; wolfssl 77 and 1055, 88, 25; mldsa-native 117 and 1804, 79, 12.](mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 4.07 | 7.00 | 26.17 | 540.01 | 5.79 | 6.49 | 0.00 | 5.86 | 32.62 |
| `smallram` | mldsa-native | 4.29 | 6.02 | 26.64 | 579.12 | 4.31 | 12.76 | 0.00 | 5.84 | 11.29 |
| `smallram` | stm32pqc | 3.47 | 5.84 | 23.98 | 510.38 | 3.70 | 1.09 | 0.00 | 20.95 | 16.76 |
| `smallram` | wolfssl | 3.90 | 6.07 | 27.32 | 596.59 | 3.90 | 1.73 | 20.16 | 8.88 | 16.43 |
| `smallcode` | wolfssl | 6.05 | 8.20 | 38.14 | 840.29 | 5.90 | 1.59 | 20.16 | 8.88 | 13.61 |
| `balanced` | wolfssl | 3.88 | 5.19 | 12.30 | 202.83 | 3.89 | 1.76 | 50.16 | 8.88 | 16.98 |
| `balanced` | stm32pqc | 3.47 | 5.49 | 21.23 | 443.05 | 3.70 | 1.11 | 0.00 | 47.95 | 16.89 |
| `fast` | pqm4 | 2.95 | 3.40 | 7.17 | 108.31 | 2.88 | 68.16 | 0.00 | 5.86 | 28.27 |
| `fast` | wolfssl | 3.56 | 4.47 | 8.49 | 116.00 | 3.43 | 2.71 | 76.00 | 8.88 | 25.15 |
| `fast` | mldsa-native | 4.40 | 5.99 | 12.91 | 198.49 | 4.41 | 72.95 | 0.00 | 5.84 | 11.94 |

### ML-DSA-87

![ML-DSA-87 on the STM32L552 (Cortex-M33, 110 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: pqm4 319 and 6250, 15, 33; mldsa-native 307 and 6391, 22, 12; stm32pqc 274 and 5569, 28, 17; wolfssl 329 and 6904, 37, 16. Goal smallcode: wolfssl 462 and 9790, 37, 14. Goal balanced: wolfssl 142 and 1954, 93, 17; stm32pqc 246 and 4922, 65, 17. Goal fast: pqm4 85 and 1026, 113, 28; wolfssl 102 and 1088, 130, 25; mldsa-native 152 and 1918, 117, 12.](mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 6.82 | 11.55 | 35.12 | 687.46 | 10.10 | 7.99 | 0.00 | 7.33 | 32.95 |
| `smallram` | mldsa-native | 7.21 | 9.61 | 33.77 | 703.04 | 7.25 | 15.02 | 0.00 | 7.32 | 11.65 |
| `smallram` | stm32pqc | 5.79 | 9.07 | 30.15 | 612.61 | 6.16 | 1.09 | 0.00 | 26.41 | 16.99 |
| `smallram` | wolfssl | 6.46 | 10.12 | 36.16 | 759.43 | 6.61 | 1.73 | 26.16 | 8.89 | 16.43 |
| `smallcode` | wolfssl | 10.18 | 13.88 | 50.78 | 1076.86 | 10.19 | 1.59 | 26.16 | 8.89 | 13.61 |
| `balanced` | wolfssl | 6.43 | 8.39 | 15.62 | 214.89 | 6.60 | 1.76 | 82.16 | 8.89 | 16.98 |
| `balanced` | stm32pqc | 5.79 | 8.59 | 27.09 | 541.37 | 6.16 | 1.11 | 0.00 | 63.41 | 17.12 |
| `fast` | pqm4 | 5.00 | 5.67 | 9.39 | 112.84 | 4.96 | 106.16 | 0.00 | 7.33 | 28.44 |
| `fast` | wolfssl | 6.02 | 7.28 | 11.17 | 119.67 | 5.90 | 2.71 | 118.00 | 8.89 | 25.14 |
| `fast` | mldsa-native | 7.42 | 9.71 | 16.73 | 210.94 | 7.46 | 109.38 | 0.00 | 7.32 | 11.99 |

### ML-KEM-512

![ML-KEM-512 on the STM32L552 (Cortex-M33, 110 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: pqm4 5.5 and 5.9, 2.8, 22; wolfssl 7.0 and 7.5, 11, 19. Goal smallcode: wolfssl 12.6 and 13.6, 14, 8.8. Goal balanced: wolfssl 7.0 and 7.5, 14, 15; stm32pqc 22.0 and 22.5, 4.7, 14. Goal fast: pqm4 5.4 and 5.9, 5.6, 25; wolfssl 6.7 and 7.3, 14, 22; mlkem-native 9.2 and 9.7, 13, 8.3.](mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 0.484 / 0.535 | 0.483 / 0.534 | 0.601 / 0.653 | 2.75 | 0.00 | 0.01 | 21.73 |
| `smallram` | wolfssl | 0.560 / 0.620 | 0.594 / 0.653 | 0.765 / 0.825 | 1.20 | 3.75 | 6.06 | 18.60 |
| `smallcode` | wolfssl | 0.990 / 1.100 | 1.067 / 1.177 | 1.381 / 1.491 | 8.59 | 0.00 | 4.98 | 8.76 |
| `balanced` | wolfssl | 0.561 / 0.620 | 0.598 / 0.658 | 0.770 / 0.830 | 8.73 | 0.00 | 4.98 | 15.18 |
| `balanced` | stm32pqc | 0.656 / 0.706 | 2.088 / 2.139 | 2.419 / 2.470 | 4.68 | 0.00 | 0.03 | 13.53 |
| `fast` | pqm4 | 0.483 / 0.535 | 0.478 / 0.530 | 0.595 / 0.647 | 5.63 | 0.00 | 0.01 | 24.53 |
| `fast` | wolfssl | 0.563 / 0.623 | 0.575 / 0.635 | 0.741 / 0.800 | 1.13 | 7.25 | 6.06 | 21.63 |
| `fast` | mlkem-native | 0.683 / 0.744 | 0.797 / 0.858 | 1.010 / 1.070 | 13.15 | 0.00 | 0.00 | 8.29 |

### ML-KEM-768

![ML-KEM-768 on the STM32L552 (Cortex-M33, 110 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: pqm4 8.8 and 9.4, 3.1, 22; wolfssl 11.0 and 11.7, 13, 19. Goal smallcode: wolfssl 20.0 and 21.2, 14, 8.8. Goal balanced: wolfssl 11.0 and 11.7, 14, 15; stm32pqc 31.4 and 32.0, 5.5, 14. Goal fast: pqm4 8.7 and 9.3, 6.6, 25; wolfssl 10.6 and 11.3, 19, 22; mlkem-native 14.4 and 15.1, 19, 8.1.](mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 0.787 / 0.851 | 0.805 / 0.869 | 0.973 / 1.037 | 3.12 | 0.00 | 0.01 | 21.62 |
| `smallram` | wolfssl | 0.920 / 0.994 | 0.974 / 1.048 | 1.212 / 1.286 | 1.20 | 5.56 | 6.06 | 18.61 |
| `smallcode` | wolfssl | 1.621 / 1.757 | 1.756 / 1.892 | 2.195 / 2.331 | 8.59 | 0.00 | 4.98 | 8.77 |
| `balanced` | wolfssl | 0.921 / 0.995 | 0.977 / 1.051 | 1.214 / 1.288 | 8.73 | 0.00 | 4.98 | 15.20 |
| `balanced` | stm32pqc | 1.073 / 1.136 | 3.001 / 3.064 | 3.455 / 3.518 | 5.49 | 0.00 | 0.03 | 13.53 |
| `fast` | pqm4 | 0.782 / 0.848 | 0.795 / 0.860 | 0.959 / 1.024 | 6.64 | 0.00 | 0.01 | 24.76 |
| `fast` | wolfssl | 0.891 / 0.965 | 0.934 / 1.009 | 1.165 / 1.239 | 1.13 | 11.56 | 6.06 | 21.64 |
| `fast` | mlkem-native | 1.116 / 1.191 | 1.292 / 1.367 | 1.580 / 1.656 | 19.23 | 0.00 | 0.00 | 8.07 |

### ML-KEM-1024

![ML-KEM-1024 on the STM32L552 (Cortex-M33, 110 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: pqm4 13.4 and 14.1, 3.8, 23; wolfssl 16.4 and 17.2, 15, 19. Goal smallcode: wolfssl 29.7 and 31.2, 14, 8.8. Goal balanced: wolfssl 16.4 and 17.2, 14, 15; stm32pqc 42.6 and 43.3, 6.5, 14. Goal fast: pqm4 13.2 and 13.9, 7.8, 25; wolfssl 15.8 and 16.6, 24, 22; mlkem-native 21.0 and 21.8, 26, 8.4.](mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 1.239 / 1.315 | 1.259 / 1.334 | 1.479 / 1.555 | 3.79 | 0.00 | 0.01 | 22.59 |
| `smallram` | wolfssl | 1.426 / 1.514 | 1.496 / 1.584 | 1.804 / 1.892 | 1.20 | 7.53 | 6.06 | 18.62 |
| `smallcode` | wolfssl | 2.538 / 2.700 | 2.699 / 2.861 | 3.266 / 3.428 | 8.59 | 0.00 | 4.98 | 8.78 |
| `balanced` | wolfssl | 1.427 / 1.515 | 1.496 / 1.584 | 1.801 / 1.889 | 8.73 | 0.00 | 4.98 | 15.20 |
| `balanced` | stm32pqc | 1.690 / 1.765 | 4.094 / 4.169 | 4.687 / 4.762 | 6.46 | 0.00 | 0.03 | 13.76 |
| `fast` | pqm4 | 1.231 / 1.307 | 1.239 / 1.316 | 1.456 / 1.533 | 7.78 | 0.00 | 0.01 | 25.10 |
| `fast` | wolfssl | 1.386 / 1.474 | 1.434 / 1.522 | 1.734 / 1.822 | 1.13 | 17.03 | 6.06 | 21.65 |
| `fast` | mlkem-native | 1.725 / 1.815 | 1.939 / 2.029 | 2.308 / 2.398 | 26.25 | 0.00 | 0.00 | 8.41 |
