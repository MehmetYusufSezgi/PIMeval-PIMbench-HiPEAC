# Corrected activation-energy workload regression — 2 November 2026

The pilot host [first-fix regression](../results/host-b/20261102T040725003575Z-energy-regression) passed 12/12. The pre-commit review confirmed its summary against the captured logs and exit statuses.

All cases used bank-level PIM, bounded INT32 inputs, the original fixed geometry and four simulator threads. Inputs: AXPY length 1024; GEMV 64 x 32; GEMM (32 x 16) x (16 x 8).

| Profile | Kernel | Original PIM-command energy (mJ) | Corrected PIM-command energy (mJ) | Runner outcome |
| --- | --- | --- | --- | --- |
| DDR4 | AXPY | 0.002127 | 0.002127 | PASS |
| DDR4 | GEMV | 0.067694 | 0.067694 | PASS |
| DDR4 | GEMM | 0.409705 | 0.409705 | PASS |
| LPDDR4 | AXPY | 0.000500 | 0.001127 | PASS |
| LPDDR4 | GEMV | 0.015984 | 0.036247 | PASS |
| LPDDR4 | GEMM | 0.084463 | 0.219827 | PASS |
| GDDR5 | AXPY | -0.000603 | 0.000706 | PASS |
| GDDR5 | GEMV | -0.019613 | 0.022700 | PASS |
| GDDR5 | GEMM | -0.142302 | 0.140371 | PASS |
| HBM2 | AXPY | 0.000506 | 0.000506 | PASS |
| HBM2 | GEMV | 0.016277 | 0.016277 | PASS |
| HBM2 | GEMM | 0.099491 | 0.099491 | PASS |

PASS requires zero launcher status, expected configuration/verification markers, no recognized printed mismatch, completed statistics and expected byte/command counts. It also requires unchanged modeled times and copy energy at printed precision, unchanged reference command energy, and increased nonnegative corrected LPDDR/GDDR command energy. The runner rejects modified INIs before execution. AXPY/GEMM success evidence retains the limitations of their original output-based verifiers.

The unchanged reference results and timing/traffic checks support that this narrow correction affects energy accounting for LPDDR/GDDR. The LPDDR totals were positive before the fix but were still affected by the faulty activation term; checking only the sign would have missed it.

These values describe 12 bounded cases at the first-fix stage. The later [clock-period regression](../results/host-b/20261105T041851710339Z-clock-energy-regression) records the results with both fixes, and the [size matrix](../results/host-b/size-bank-matrix-2026-11-05.csv) and [shape sweep](../results/host-b/20261106T040600853459Z-shape-sweep) extend the PC evaluation. Physical energy interpretation remains subject to profile provenance and the intended transfer-energy model.
