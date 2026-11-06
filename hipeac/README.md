# HiPEAC study records

This directory records the bank-level LPDDR4 and GDDR5 evaluation against DDR4 and HBM2. The PC checkpoint includes the two energy corrections, the 48-case size and bank-count matrix, and the 32-case GEMV and GEMM shape sweep.

- [PROGRESS.md](PROGRESS.md): completed work, decisions, pending work and limitations.
- [REPRODUCE.md](REPRODUCE.md) gives the build commands, the regression for both energy fixes, and the two experiment runners.
- [Initial matrix](results/size-bank-matrix-2026-11-05.csv) combines the 48 Ekin cases and identifies each source capture.
- [Shape sweep](results/20261106T040600853459Z-shape-sweep/) holds the 32 Ekin cases, including eight repeated controls.
- [Results draft](report/HiPEAC_Results_Draft.md) and [comparison figures](report/HiPEAC_Initial_Matrix_Figures.pdf) present the PC evaluation.
- [Clock regression](results/20261105T041851710339Z-clock-energy-regression/) holds the 12-case comparison with both energy fixes.
- [findings/memory-parameter-audit-2026-11-02.md](findings/memory-parameter-audit-2026-11-02.md): profile table, bandwidth/geometry interpretation and unresolved energy-unit questions.
- [scripts/audit_memory_parameters.py](scripts/audit_memory_parameters.py): collect compiled parameters and controlled clock-scaling observations from the current checkout.

## Recording future work

For each session, append a dated entry to PROGRESS.md with the code revision, changed files, commands, outcome and next step. Save small raw logs, the platform/environment, input dimensions and configurations under a new directory in hipeac/results/. Keep results from different PCs and dates separate.

Commit reviewed records with the corresponding changes. Record failed experiments as failures. A successful build or a zero exit code alone is not a numerical correctness result: the original AXPY/GEMM verifiers can print a mismatch without returning a failing exit status.

The first archived logs were extracted from terminal output supplied by the user. They are labelled transcript copies; their process exit statuses and simulator wall times were not captured. Future tee captures should be saved directly in this directory.

Build outputs (*.out, *.o and libpimeval build/library directories) remain covered by the original .gitignore. Keep the original repository license and attribution.
