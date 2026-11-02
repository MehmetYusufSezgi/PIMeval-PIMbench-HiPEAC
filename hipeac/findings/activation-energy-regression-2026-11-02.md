# Corrected activation-energy workload regression — 2 November 2026

Host: Ekin PC. Run: [20261102T040725003575Z-energy-regression](../results/20261102T040725003575Z-energy-regression). The supplied console output from run_energy_regression.py reports 12/12 cases passed. The raw files and source parent/diff metadata are on the PC; this note transcribes the supplied summary rather than claiming independent execution or inspection of those raw files.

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

These are analytical model estimates for 12 small cases. The results do not prove physical energy accuracy, correctness for every input/architecture, or an error in a published paper figure. Unit/current/profile provenance and the larger evaluation remain pending. Original negative values remain preserved in the earlier results directories.
