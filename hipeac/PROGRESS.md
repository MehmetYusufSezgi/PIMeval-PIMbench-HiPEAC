# HiPEAC progress log

## Scope and baseline

- Main study: evaluate LPDDR4 and GDDR5 with DDR4 and HBM2 references.
- Initial PIM architecture: bank-level PIM.
- Workloads: AXPY, GEMV and GEMM, with deterministic bounded INT32 inputs.
- Later platform reproduction: Xavier NX and Orin NX, after the PC study is stable.
- Other extensions remain undecided: tiling, pipelining, shared host-link controls and repeated-GEMV reuse are not required for the committed study.
- Target: full report draft by 20 November 2026; supervisor handoff by 22 November; feedback and submission by 30 November.
- Original upstream: https://github.com/UVA-LavaLab/PIMeval-PIMbench
- Baseline commit: 19ae831ccb522af8e66cad73677655d6e676d764.
- Working repository: https://github.com/MehmetYusufSezgi/PIMeval-PIMbench-HiPEAC (now private, as reported on 2 November).
- Working branch: hipeac-study.

LPDDR/GDDR support already exists in the paper and public code. The paper omits their detailed evaluation (section 10, page 22). Effective transfer bandwidth, invocation overhead and resident-data reuse are already discussed. Our claims must distinguish reproduction/additional evaluation from a new implementation or model.

## 2026-10-29 — Repository setup and first PC

Completed, based on the supplied terminal output:

- Forked and cloned the public repository.
- Created hipeac-study from the pinned baseline, added the upstream remote and pushed the branch.
- Built libpimeval and the AXPY, GEMV and GEMM PIM executables using -O3 and C++17.
- Ran DDR4 bank-level smoke checks: AXPY length 1024; GEMV 64 × 32; GEMM (32 × 16) × (16 × 8), with verification enabled.
- AXPY reported no mismatch, GEMV printed Correct Answer!!, and GEMM completed its verification without Incorrect Result.
- Logs were originally saved outside the repository at ../hipeac-results/baseline/.

The first PC's complete hardware/toolchain record and original raw log files were not uploaded. Preserve those files on that PC. Its reported traffic, command counts, modeled runtimes and energies match the Ekin results below to the printed precision.

## 2026-10-30 — Ekin PC baseline reproduced

Completed:

- Checked out hipeac-study; HEAD reported the pinned baseline.
- Recorded Ubuntu 22.04.5 LTS, kernel 6.8.0-138-generic, x86_64.
- CPU: Intel Core i5-1335U; lscpu reported 10 cores and 12 logical CPUs. free -h reported 30 GiB usable RAM.
- Toolchain: GCC 11.4.0, GNU Make 4.3, Python 3.10.12.
- Built the original library and all three selected benchmarks successfully using make -j4.
- Repeated all three DDR4 smoke cases with verification enabled and no reported mismatch.

Common simulator settings: PIM_FUNCTIONAL; PIM_DEVICE_BANK_LEVEL; one rank; 128 banks/rank; 32 subarrays/bank; 1024 rows/subarray; 8192 columns/subarray; four simulator threads; load balancing enabled. Memory profile: configs/taco/DDR4_8Gb_x16_3200.ini.

| Workload | Input | H→PIM bytes | PIM→H bytes | Copy time (µs) | PIM command time (µs) | Copy energy (mJ) | PIM command energy (mJ) | Verification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AXPY | 1024 elements | 8192 | 4096 | 0.447 | 0.175 | 0.000120 | 0.002127 | No mismatch reported |
| GEMV | 64 × 32 | 8192 | 256 | 0.307 | 4.930 | 0.000083 | 0.067694 | Correct Answer!! |
| GEMM | (32 × 16) × (16 × 8) | 16384 | 1024 | 0.633 | 39.120 | 0.000170 | 0.409705 | Verification ran without mismatch |

Evidence: [results/2026-10-30-ekin-ddr4](results/2026-10-30-ekin-ddr4). Reported times and energies are analytical simulator predictions, not measured physical PIM performance. Wall time was not recorded. These small checks do not establish correctness for all shapes or data values.

This record adds documentation and test evidence; no simulator, benchmark or memory-profile source changes had been made at the time of these runs.

## 2026-10-30 — LPDDR4/GDDR5/HBM2 smoke checks and energy anomaly

Evidence: [results/20261030T043406Z-ekin-memory-smoke](results/20261030T043406Z-ekin-memory-smoke), executed at revision 9d0ab1da1150b6f431812fa4458bfe30253d75df (study records added; simulator source unchanged from the original baseline).

- All nine expected runs are present. Their recorded pipefail pipeline statuses are zero; no numerical mismatch/error was reported.
- Each GEMV printed Correct Answer!!; each GEMM reached its verification stage.
- Geometry, thread count, load balancing, copied bytes and PIM command counts match the DDR4 cases.
- Saved profile timings agree with the reported row-read and tCCD values; copy times agree with the current rank-bandwidth equation to printed precision.
- Source working-tree status at execution shows only the new results directory as untracked.
- [smoke-comparison-2026-10-30.csv](results/smoke-comparison-2026-10-30.csv) combines the three DDR4 cases and nine new cases. Raw energy values are preserved and explicitly flagged.

| Profile | AXPY: copy + commands (µs) | GEMV: copy + commands (µs) | GEMM: copy + commands (µs) | Energy status |
| --- | --- | --- | --- | --- |
| DDR4 | 0.622 | 5.237 | 39.753 | Nonnegative; physical accuracy not validated |
| LPDDR4 | 0.584 | 4.455 | 33.654 | Activation formula inconsistent |
| GDDR5 | 0.615 | 5.629 | 43.145 | Negative command energy in all three cases |
| HBM2 | 0.197 | 4.879 | 38.737 | Nonnegative; physical accuracy not validated |

These are sums of rounded analytical copy and PIM command times. They exclude unreported host work/invocation overhead, and are not broad workload performance conclusions.

Concrete issue: LPDDR and GDDR activation-energy getters multiply IDD0 by tRP while DDR/HBM use tRAS. For the supplied profiles this makes activation negative and breaks the identity activation + precharge = combined activation/precharge. The bank-level model consumes the split getters. See [findings/activation-energy-2026-10-30.md](findings/activation-energy-2026-10-30.md).

The unmodified results are retained. A separate two-line correction and regression diagnostic are prepared; clean rebuilding and end-to-end reruns on the user PC are pending. No energy-efficiency ranking for LPDDR/GDDR should use the original figures.

## 2026-11-02 — Correction applied and PC parameter check passed

Based on the supplied Ekin PC terminal output:

- Applied the two activation-energy corrections and added the C++ parameter diagnostic on hipeac-study.
- Clean rebuilt libpimeval and rebuilt AXPY, GEMV and GEMM with the original optimized build settings.
- Compiled and ran the diagnostic on all four memory profiles. Every profile reported nonnegative=1 and consistent=1; the command completed successfully.
- LPDDR4 activation changed from -364.8 to 1267.2; GDDR5 changed from -2568 to 840, in the getters' existing model units. Activation + precharge now equals the combined getter.
- DDR4/HBM2 values and all four reported bandwidth/row-read/tCCD values match the earlier diagnostic.

Direct captures were saved on the PC under [results/20261102T035818Z-ekin-energy-check](results/20261102T035818Z-ekin-energy-check). The source parent revision is in that directory's parent-commit.txt; the correction was still a working-tree change during the check. The raw captures have not been independently downloaded for review; the terminal transcript establishes this entry.

The 12 corrected workload reruns remain pending. A new [runner](scripts/run_energy_regression.py) compares their numerical-verification evidence, traffic, command counts, rounded modeled times and energy against the original raw logs. The runner also records simulator wall time separately. Neither the parameter check nor this bounded regression establishes physical energy accuracy.

## 2026-11-02 — Corrected workload regression passed: 12/12

The supplied Ekin PC terminal output from scripts/run_energy_regression.py reports 12/12 cases passed. Actual run directory: [results/20261102T040725003575Z-energy-regression](results/20261102T040725003575Z-energy-regression). This entry reviews the runner's console summary; the raw captures/validation JSON remain on the PC and have not been independently downloaded.

- All three fixed-size kernels passed the runner's existing-verifier output checks for all four profiles, with zero launcher status and completed statistics.
- Expected copied bytes and command counts matched. Modeled copy/command times and copy energy matched their original values at printed precision.
- DDR4/HBM2 PIM-command energies were unchanged in all six reference cases.
- LPDDR4 PIM-command energies increased to 0.001127 mJ (AXPY), 0.036247 mJ (GEMV), and 0.219827 mJ (GEMM).
- GDDR5 PIM-command energies changed from negative values to 0.000706 mJ (AXPY), 0.022700 mJ (GEMV), and 0.140371 mJ (GEMM).
- The runner checked the INIs against the original baseline before execution and captured revision/working changes, hashes, configurations, commands, logs, exit statuses, summary.csv and validation.json in the new directory.

Detailed energy comparison: [findings/activation-energy-regression-2026-11-02.md](findings/activation-energy-regression-2026-11-02.md). The correction and bounded regression are ready to commit with their evidence. This is a validated internal consistency correction for these cases, not a performance optimization or physical calibration. The dimensional/provenance audit and main size/resource experiments remain pending.

## Current status

- [x] W1-01: PC environment, original builds and first bounded DDR4 correctness checks recorded on the Ekin PC.
- [ ] W1-04: Complete the four-profile parameter/provenance and transfer-equation audit.
- [ ] W1-06: Define the full size/resource comparison matrix and repeatable result collection.
- [x] W2-03: Initial functional smoke checks complete for all three kernels on LPDDR4, GDDR5 and HBM2.
- [x] Apply the activation-energy correction, clean rebuild and pass the four-profile parameter diagnostic on the Ekin PC.
- [x] Rerun the 12 small workload cases and compare timing, traffic, verification evidence and energy; 12/12 passed on the Ekin PC.
- [ ] Main experiments, report and late Jetson reproduction.

## Findings to carry forward

1. The audited DDR4, LPDDR4 and GDDR5 parameter classes use a fixed typical rank bandwidth of 25.6 GB/s; HBM uses 285 GB/s. Equal copy times for DDR4/LPDDR/GDDR are therefore possible by construction. These defaults must be documented and audited before physical-device conclusions.
2. The host-copy equation divides bytes by aggregate rank bandwidth. It uses a 1024^3 conversion although the printed label says GB/s; retain this behavior for baseline reproduction and document the unit convention.
3. Memory timing files and simulator geometry are separate inputs. The first checks deliberately keep the same simulator geometry; they are not capacity-matched physical product configurations.
4. AXPY and GEMM do not print an explicit success message and can return zero after a numerical mismatch. Inspect the output, verification markers and expected statistics.
5. Jetsons reproduce a simulator on ARM; they do not validate predictions against physical PIM hardware.

## Next session

Commit the two-header correction, diagnostic, runner, progress/findings and both new Ekin validation directories. Then complete W1-04: audit timing/energy units, profile provenance, bandwidth defaults and resource assumptions before choosing the main size/resource comparison matrix. Preserve the original results and keep physical-energy claims pending that audit.
