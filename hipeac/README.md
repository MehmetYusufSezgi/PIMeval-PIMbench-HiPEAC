# HiPEAC study records

This directory tracks the LPDDR/GDDR evaluation and its reproduction on different host platforms.

- [PROGRESS.md](PROGRESS.md): completed work, decisions, pending work and limitations.
- [results/2026-10-30-ekin-ddr4/](results/2026-10-30-ekin-ddr4/): the first verified DDR4 smoke checks on the Ekin PC.
- [REPRODUCE.md](REPRODUCE.md): build and verification commands, plus the next LPDDR4/GDDR5/HBM2 checks.
- [scripts/run_energy_regression.py](scripts/run_energy_regression.py): rerun the 12 bounded cases after the activation-energy correction and compare with the original logs.
- [findings/memory-parameter-audit-2026-11-02.md](findings/memory-parameter-audit-2026-11-02.md): profile table, bandwidth/geometry interpretation and unresolved energy-unit questions.
- [scripts/audit_memory_parameters.py](scripts/audit_memory_parameters.py): collect compiled parameters and controlled clock-scaling observations from the current checkout.

## Recording future work

For each session, append a dated entry to PROGRESS.md with the code revision, changed files, commands, outcome and next step. Save small raw logs, the platform/environment, input dimensions and configurations under a new directory in hipeac/results/. Keep results from different PCs and dates separate.

Commit reviewed records with the corresponding changes. Record failed experiments as failures. A successful build or a zero exit code alone is not a numerical correctness result: the original AXPY/GEMM verifiers can print a mismatch without returning a failing exit status.

The first archived logs were extracted from terminal output supplied by the user. They are labelled transcript copies; their process exit statuses and simulator wall times were not captured. Future tee captures should be saved directly in this directory.

Build outputs (*.out, *.o and libpimeval build/library directories) remain covered by the original .gitignore. Keep the original repository license and attribution.
