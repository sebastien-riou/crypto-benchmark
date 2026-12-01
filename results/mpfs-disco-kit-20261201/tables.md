## mpfs-disco-kit-rv64gc

### ML-DSA-44

![ML-DSA-44 on the PolarFire SoC (RV64GC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 16 and 337, 15, 12; wolfssl 19 and 396, 28, 19. Goal smallcode: wolfssl 57 and 1235, 28, 17. Goal balanced: wolfssl 11 and 209, 44, 19. Goal fast: wolfssl 6.1 and 90, 63, 32; mldsa-native 11 and 178, 53, 12.](mpfs-disco-kit-rv64gc-mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 1.56 | 2.73 | 9.63 | 201.97 | 1.67 | 11.11 | 0.00 | 3.79 | 11.66 |
| `smallram` | wolfssl | 1.45 | 3.17 | 11.31 | 237.80 | 1.61 | 2.10 | 15.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 6.50 | 8.51 | 34.26 | 741.15 | 6.41 | 1.98 | 15.16 | 10.88 | 17.43 |
| `balanced` | wolfssl | 1.45 | 2.72 | 6.89 | 125.31 | 1.61 | 2.13 | 31.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 1.21 | 1.84 | 3.67 | 53.83 | 1.20 | 2.89 | 49.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 1.59 | 2.83 | 6.42 | 107.08 | 1.71 | 49.03 | 0.00 | 3.79 | 11.74 |

### ML-DSA-65

![ML-DSA-65 on the PolarFire SoC (RV64GC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 29 and 622, 19, 11; wolfssl 36 and 778, 33, 19. Goal smallcode: wolfssl 112 and 2495, 33, 17. Goal balanced: wolfssl 19 and 334, 63, 19. Goal fast: wolfssl 9.5 and 137, 90, 32; mldsa-native 17 and 279, 79, 12.](mpfs-disco-kit-rv64gc-mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 2.65 | 4.19 | 17.46 | 373.28 | 2.75 | 12.88 | 0.00 | 5.85 | 11.19 |
| `smallram` | wolfssl | 2.46 | 5.11 | 21.72 | 466.85 | 2.60 | 2.10 | 20.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 11.58 | 14.09 | 67.46 | 1497.00 | 11.04 | 1.98 | 20.16 | 10.88 | 17.43 |
| `balanced` | wolfssl | 2.46 | 4.16 | 11.20 | 200.19 | 2.60 | 2.13 | 50.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 2.04 | 2.84 | 5.70 | 82.12 | 1.99 | 2.89 | 76.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 2.71 | 4.33 | 10.19 | 167.38 | 2.80 | 73.16 | 0.00 | 5.85 | 11.91 |

### ML-DSA-87

![ML-DSA-87 on the PolarFire SoC (RV64GC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 37 and 746, 22, 12; wolfssl 48 and 981, 39, 19. Goal smallcode: wolfssl 148 and 3170, 39, 17. Goal balanced: wolfssl 23 and 358, 95, 19. Goal fast: wolfssl 12 and 145, 132, 32; mldsa-native 21 and 299, 117, 12.](mpfs-disco-kit-rv64gc-mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 4.41 | 6.53 | 21.93 | 447.60 | 4.56 | 15.12 | 0.00 | 7.32 | 11.53 |
| `smallram` | wolfssl | 4.01 | 8.32 | 28.51 | 588.31 | 4.27 | 2.10 | 26.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 19.39 | 23.87 | 89.03 | 1902.01 | 19.06 | 1.98 | 26.16 | 10.88 | 17.42 |
| `balanced` | wolfssl | 4.00 | 6.43 | 13.75 | 214.83 | 4.27 | 2.13 | 82.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 3.41 | 4.55 | 7.41 | 87.14 | 3.39 | 2.89 | 118.00 | 10.88 | 31.94 |
| `fast` | mldsa-native | 4.53 | 6.83 | 12.88 | 179.43 | 4.68 | 109.58 | 0.00 | 7.32 | 11.97 |

### ML-KEM-512

![ML-KEM-512 on the PolarFire SoC (RV64GC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 1.2 and 1.3, 13, 17. Goal smallcode: wolfssl 3.8 and 4.2, 14, 10. Goal balanced: wolfssl 1.2 and 1.3, 14, 12. Goal fast: wolfssl 1.0 and 1.1, 17, 24; mlkem-native 1.3 and 1.4, 13, 7.8.](mpfs-disco-kit-rv64gc-mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 0.465 / 0.495 | 0.536 / 0.566 | 0.746 / 0.776 | 1.46 | 3.75 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 1.779 / 2.002 | 1.801 / 2.025 | 2.303 / 2.526 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 0.461 / 0.491 | 0.533 / 0.563 | 0.742 / 0.772 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 0.413 / 0.445 | 0.458 / 0.490 | 0.610 / 0.642 | 1.48 | 7.25 | 8.08 | 24.29 |
| `fast` | mlkem-native | 0.472 / 0.502 | 0.611 / 0.641 | 0.798 / 0.828 | 13.33 | 0.00 | 0.00 | 7.77 |

### ML-KEM-768

![ML-KEM-768 on the PolarFire SoC (RV64GC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 1.90 and 1.96, 15, 17. Goal smallcode: wolfssl 6.10 and 6.56, 14, 10. Goal balanced: wolfssl 1.88 and 1.95, 14, 12. Goal fast: wolfssl 1.62 and 1.68, 21, 24; mlkem-native 2.01 and 2.07, 19, 7.8.](mpfs-disco-kit-rv64gc-mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 0.765 / 0.802 | 0.856 / 0.893 | 1.139 / 1.176 | 1.46 | 5.56 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 2.816 / 3.088 | 2.953 / 3.226 | 3.663 / 3.936 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 0.756 / 0.794 | 0.847 / 0.885 | 1.129 / 1.167 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 0.695 / 0.734 | 0.764 / 0.803 | 0.970 / 1.010 | 1.48 | 11.56 | 8.08 | 24.29 |
| `fast` | mlkem-native | 0.776 / 0.813 | 0.956 / 0.993 | 1.204 / 1.242 | 19.36 | 0.00 | 0.00 | 7.79 |

### ML-KEM-1024

![ML-KEM-1024 on the PolarFire SoC (RV64GC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 2.7 and 2.8, 17, 17. Goal smallcode: wolfssl 9.4 and 9.9, 14, 10. Goal balanced: wolfssl 2.7 and 2.8, 14, 12. Goal fast: wolfssl 2.4 and 2.5, 27, 24; mlkem-native 2.8 and 2.9, 26, 8.1.](mpfs-disco-kit-rv64gc-mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 1.162 / 1.206 | 1.272 / 1.316 | 1.632 / 1.676 | 1.46 | 7.53 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 4.522 / 4.852 | 4.676 / 5.006 | 5.617 / 5.947 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 1.150 / 1.194 | 1.256 / 1.300 | 1.614 / 1.659 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 1.086 / 1.133 | 1.165 / 1.212 | 1.430 / 1.476 | 1.48 | 17.03 | 8.08 | 24.29 |
| `fast` | mlkem-native | 1.173 / 1.216 | 1.389 / 1.432 | 1.704 / 1.748 | 26.34 | 0.00 | 0.00 | 8.10 |

## mpfs-disco-kit-rv64imac

### ML-DSA-44

![ML-DSA-44 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 33 and 687, 15, 12; wolfssl 36 and 768, 28, 19. Goal smallcode: wolfssl 135 and 2939, 28, 17. Goal balanced: wolfssl 21 and 382, 44, 19. Goal fast: wolfssl 11 and 157, 63, 32; mldsa-native 22 and 365, 53, 12.](mpfs-disco-kit-rv64imac-mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 3.04 | 5.71 | 19.75 | 412.34 | 3.41 | 11.11 | 0.00 | 3.79 | 11.65 |
| `smallram` | wolfssl | 2.85 | 5.99 | 21.79 | 460.72 | 3.18 | 2.10 | 15.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 15.91 | 19.79 | 81.19 | 1763.55 | 15.62 | 1.98 | 15.16 | 10.88 | 17.42 |
| `balanced` | wolfssl | 2.85 | 5.06 | 12.69 | 228.90 | 3.18 | 2.13 | 31.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 2.26 | 3.23 | 6.43 | 94.05 | 2.28 | 2.90 | 49.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 3.01 | 5.73 | 13.08 | 219.26 | 3.35 | 49.03 | 0.00 | 3.79 | 11.73 |

### ML-DSA-65

![ML-DSA-65 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 59 and 1246, 19, 11; wolfssl 71 and 1525, 33, 19. Goal smallcode: wolfssl 268 and 5970, 33, 17. Goal balanced: wolfssl 34 and 608, 63, 19. Goal fast: wolfssl 17 and 238, 90, 32; mldsa-native 34 and 560, 79, 12.](mpfs-disco-kit-rv64imac-mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 5.17 | 8.61 | 35.17 | 747.50 | 5.48 | 12.88 | 0.00 | 5.85 | 11.19 |
| `smallram` | wolfssl | 4.87 | 9.75 | 42.32 | 915.24 | 5.21 | 2.10 | 20.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 28.50 | 32.98 | 160.72 | 3582.18 | 27.09 | 1.98 | 20.16 | 10.88 | 17.42 |
| `balanced` | wolfssl | 4.87 | 7.79 | 20.61 | 364.81 | 5.21 | 2.13 | 50.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 3.86 | 5.08 | 10.04 | 142.76 | 3.85 | 2.90 | 76.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 5.08 | 8.62 | 20.38 | 335.89 | 5.43 | 73.16 | 0.00 | 5.85 | 11.91 |

### ML-DSA-87

![ML-DSA-87 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 73 and 1486, 22, 12; wolfssl 93 and 1940, 39, 19. Goal smallcode: wolfssl 358 and 7689, 39, 17. Goal balanced: wolfssl 43 and 657, 95, 19. Goal fast: wolfssl 22 and 252, 132, 32; mldsa-native 42 and 595, 117, 12.](mpfs-disco-kit-rv64imac-mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 8.56 | 13.31 | 43.98 | 891.81 | 9.04 | 15.12 | 0.00 | 7.32 | 11.53 |
| `smallram` | wolfssl | 8.14 | 16.09 | 56.02 | 1164.02 | 8.70 | 2.10 | 26.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 48.53 | 56.90 | 214.88 | 4613.21 | 47.51 | 1.98 | 26.16 | 10.88 | 17.43 |
| `balanced` | wolfssl | 8.14 | 12.20 | 25.58 | 394.06 | 8.70 | 2.13 | 82.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 6.59 | 8.27 | 13.22 | 151.32 | 6.68 | 2.90 | 118.00 | 10.88 | 31.96 |
| `fast` | mldsa-native | 8.41 | 13.35 | 25.38 | 356.93 | 8.91 | 109.58 | 0.00 | 7.32 | 11.97 |

### ML-KEM-512

![ML-KEM-512 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 2.2 and 2.3, 13, 17. Goal smallcode: wolfssl 8.9 and 9.9, 14, 10. Goal balanced: wolfssl 2.2 and 2.3, 14, 12. Goal fast: wolfssl 1.8 and 1.9, 17, 24; mlkem-native 2.4 and 2.5, 13, 7.8.](mpfs-disco-kit-rv64imac-mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 0.865 / 0.929 | 0.944 / 1.007 | 1.324 / 1.388 | 1.46 | 3.75 | 8.08 | 16.65 |
| `smallcode` | wolfssl | 4.274 / 4.837 | 4.217 / 4.781 | 5.353 / 5.918 | 8.87 | 0.00 | 5.01 | 10.37 |
| `balanced` | wolfssl | 0.867 / 0.931 | 0.938 / 1.002 | 1.320 / 1.384 | 8.99 | 0.00 | 5.01 | 11.52 |
| `fast` | wolfssl | 0.740 / 0.807 | 0.805 / 0.871 | 1.065 / 1.132 | 1.48 | 7.25 | 8.08 | 24.28 |
| `fast` | mlkem-native | 0.902 / 0.965 | 1.085 / 1.148 | 1.452 / 1.514 | 13.33 | 0.00 | 0.00 | 7.77 |

### ML-KEM-768

![ML-KEM-768 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 3.4 and 3.5, 15, 17. Goal smallcode: wolfssl 14.5 and 15.6, 14, 10. Goal balanced: wolfssl 3.4 and 3.5, 14, 12. Goal fast: wolfssl 2.9 and 3.0, 21, 24; mlkem-native 3.6 and 3.8, 19, 7.8.](mpfs-disco-kit-rv64imac-mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 1.423 / 1.502 | 1.528 / 1.607 | 2.050 / 2.129 | 1.46 | 5.56 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 6.814 / 7.509 | 7.031 / 7.726 | 8.677 / 9.373 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 1.426 / 1.506 | 1.519 / 1.599 | 2.043 / 2.122 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 1.254 / 1.336 | 1.362 / 1.445 | 1.720 / 1.803 | 1.48 | 11.56 | 8.08 | 24.29 |
| `fast` | mlkem-native | 1.457 / 1.535 | 1.697 / 1.775 | 2.188 / 2.265 | 19.36 | 0.00 | 0.00 | 7.78 |

### ML-KEM-1024

![ML-KEM-1024 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 5.0 and 5.1, 17, 17. Goal smallcode: wolfssl 22.2 and 23.6, 14, 10. Goal balanced: wolfssl 5.0 and 5.1, 14, 12. Goal fast: wolfssl 4.2 and 4.4, 27, 24; mlkem-native 5.2 and 5.3, 26, 8.1.](mpfs-disco-kit-rv64imac-mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 2.180 / 2.273 | 2.310 / 2.404 | 2.983 / 3.077 | 1.46 | 7.53 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 10.895 / 11.728 | 11.131 / 11.964 | 13.313 / 14.146 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 2.186 / 2.280 | 2.297 / 2.391 | 2.973 / 3.067 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 1.984 / 2.082 | 2.096 / 2.194 | 2.550 / 2.647 | 1.48 | 17.03 | 8.08 | 24.29 |
| `fast` | mlkem-native | 2.200 / 2.292 | 2.479 / 2.571 | 3.110 / 3.202 | 26.34 | 0.00 | 0.00 | 8.09 |
