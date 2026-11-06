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

Direct captures are in the [Ekin parameter check](results/20261102T035818Z-ekin-energy-check). The directory records the parent revision, working-tree correction, and build and diagnostic exit statuses.

The [runner](scripts/run_energy_regression.py) compares numerical verification, traffic, command counts, modeled timing and energy with the original raw logs. It records simulator wall time separately. The parameter check establishes internal consistency for the four profiles.

## 2026-11-02 — Corrected workload regression passed: 12/12

The [Ekin first-fix workload regression](results/20261102T040725003575Z-energy-regression) passed 12/12. The pre-commit review confirmed the summary and validation JSON against the raw logs.

- All three fixed-size kernels passed the runner's existing-verifier output checks for all four profiles, with zero launcher status and completed statistics.
- Expected copied bytes and command counts matched. Modeled copy/command times and copy energy matched their original values at printed precision.
- DDR4/HBM2 PIM-command energies were unchanged in all six reference cases.
- LPDDR4 PIM-command energies increased to 0.001127 mJ (AXPY), 0.036247 mJ (GEMV), and 0.219827 mJ (GEMM).
- GDDR5 PIM-command energies changed from negative values to 0.000706 mJ (AXPY), 0.022700 mJ (GEMV), and 0.140371 mJ (GEMM).
- The runner checked the INIs against the original baseline before execution and captured revision/working changes, hashes, configurations, commands, logs, exit statuses, summary.csv and validation.json in the new directory.

The correction and bounded regression establish internal consistency for these cases. The [detailed comparison](findings/activation-energy-regression-2026-11-02.md) records the first-fix values.

## 2026-11-02 — Push confirmed; parameter audit started

The activation cycle-count correction and its regression were pushed in commit `ef0387262582793240e6a98b40c0c8f3114c2354`.

The [parameter audit](findings/memory-parameter-audit-2026-11-02.md) records the four profiles, their actual GDL/SIMD widths, default bandwidths, timing conversions and synthetic geometry. Source tracing and compiled parameter probing were completed in the assistant environment against pinned code plus the two activation corrections. A read-only collector is prepared for the current Ekin checkout.

Open audit items include clock-cycle-to-time conversion in activation/precharge energy, dimensions in the host-copy energy equation, physical current/profile provenance and the system/channel interpretation. No further simulator-model correction is made in this audit. The earlier 12-case regression remains valid for its recorded model revision.

## 2026-11-02 — Ekin audit collected; clock-conversion discrepancy reproduced

The [pre-correction audit](results/20261102T044229042932Z-parameter-audit) shows that doubling tCK doubles row-read time while combined activation/precharge energy stays constant for all four profiles. The reported GDL widths and bandwidth defaults agree with the source audit. The pre-commit review confirmed the parameter CSV against the probe output.

Downstream tracing shows these cycle-valued activation/precharge terms are converted directly as pJ, without a later clock factor in the bank-level energy contribution. A [separate candidate correction](findings/clock-energy-units-2026-11-02.md) adds tCK to the activate, precharge and combined getters in all four parameter classes. This retains the earlier LPDDR/GDDR timing-term correction.

The candidate passed the eight-row parameter comparison in the assistant environment. A deliberately stale library failed the comparison as intended. The prior 12/12 workload result belongs to the first correction's model stage.

## 2026-11-05 — Ekin clock-period validation passed

The supplied Ekin console output records a clean rebuild of libpimeval and relinking of AXPY, GEMV and GEMM. Doubling tCK now doubles both the reported row-read time and the combined activation/precharge energy for DDR4, LPDDR4, GDDR5 and HBM2. The comparison against the November 2 audit passed all eight parameter rows, covering both clock settings for each profile.

The [audit review](results/20261105T035501161266Z-parameter-audit/REVIEW.md) links the parameter report and the rebuild logs. The [clock conversion finding](findings/clock-energy-units-2026-11-02.md) records the implementation change and its validation. The workload comparison followed this parameter check.

## 2026-11-05 — Ekin clock workload regression and size pilot

Both captures used parent revision `ef0387262582793240e6a98b40c0c8f3114c2354` with the clock correction in the working tree. The archive includes the raw logs, per-case validation and input hashes. All 65 shared source, library, executable and profile hashes agree between the two captures.

- [Clock workload regression](results/20261105T041851710339Z-clock-energy-regression) passed 12/12 against the first-fix captures. Traffic, command counts, modeled timing and copy energy matched at printed precision. The command-energy changes matched the clock conversion model.
- [Size pilot](results/20261105T042535409674Z-size-pilot) passed 36/36. It covers 32,768 and 65,536 outputs at 128 banks, and 32,768 outputs at 64 banks. The modeled metrics match the local reproduction at printed precision.
- [Pilot findings and copy audit](findings/clock-regression-copy-audit-and-size-pilot-2026-11-05.md) record the profile comparison, the equal timing for the two-region cases and the unit mismatch in the host-copy dynamic-energy term. Use copy energy as a diagnostic and report modeled copy and PIM-command times separately.

## 2026-11-05 — Initial size and bank-count matrix completed

The Ekin summary from [results/20261105T044149580207Z-size-pilot](results/20261105T044149580207Z-size-pilot) reports 12/12 passing cases at 65,536 outputs and 64 banks. Together with the preceding pilot, this completes 48 cases across four memory profiles, three workloads, two output lengths and two bank counts.

- All 12 final CSV rows have launcher status 0 and a passing verdict. Their modeled fields agree with the local reproduction at printed precision.
- At 65,536 outputs, reducing bank count from 128 to 64 increases modeled command time by 1.95–1.99 times. Copy times match at printed precision because payload and rank count agree.
- The four-region command times agree with the model prediction to within 0.002 µs, inside the 0.003 µs rounding allowance.
- [Combined 48-case CSV](results/size-bank-matrix-2026-11-05.csv) preserves the original values and identifies the source capture for each row.

The pre-commit review confirmed all 48 raw logs against the two source summaries and the combined CSV.

## 2026-11-06 — Initial results draft and shape sweep

Prepared `HiPEAC_Results_Draft.md` and `HiPEAC_Initial_Matrix_Figures.pdf` from the initial matrix and energy regression summaries. The draft and figures cover the modeled copy and command times, bank-count scaling and the two energy corrections. Their project location is `hipeac/report/`.

Added the [GEMV and GEMM shape sweep](REPRODUCE.md#gemv-and-gemm-shape-sweep) to the pilot runner. It fixes the row count at 32,768 and bank count at 128 while varying the GEMV and GEMM inner dimensions and the GEMM output width. The local build with both energy fixes passed all 32 cases. The eight repeated shapes matched the earlier Ekin `mid-128` values for traffic, commands, modeled timing and modeled energy at printed precision. The existing `mid-128` tier also passed all 12 cases after the runner update.

## 2026-11-06 — Ekin shape sweep completed

The [Ekin shape-sweep capture](results/20261106T040600853459Z-shape-sweep) passed 32/32 cases with zero launcher exit statuses. The supplied `summary.csv` covers all eight shapes for each of the four profiles. Traffic, command counts and modeled timing and energy agree with the local sweep at printed precision. The eight repeated controls also agree with the original Ekin `mid-128` values. Host wall times were recorded separately.

- GDDR5 had the lowest modeled command time and command energy in every shape. HBM2 had the lowest sum of modeled copy and command times under the configured bandwidths.
- With 16 times more inner terms, command time rose 15.70–15.72× in GEMV and 15.64–15.67× in GEMM. The fixed output payload accounts for the smaller increase in modeled copy time.
- Increasing GEMM output width from two to 32 columns at inner dimension 32 increased both transfer directions and command count by exactly 16×. Modeled copy and command times also increased by approximately 16×. The benchmark streams the left matrix for each output column.

The [results draft](report/HiPEAC_Results_Draft.md) includes these findings. The captured summary CSV has SHA-256 `5269d9a82e1341b6f7d8b9d21a2300532e71274edd65844c9d643c0fa56fcef3`.

## 2026-11-06 — PC pre-commit review

The review snapshot used parent revision `7f621ef562fd0d19ad633832cc3d6d57b22947c8` with the shape runner, study documents and new run capture in the working tree. The review checked 116 workload logs from the original smoke runs, both energy regressions, the initial matrix and the shape sweep against their summaries. It also checked eight probe rows in each clock audit and matched all four current binary hashes with the four runs using both energy fixes.

A clean rebuild from the snapshot reproduced the 12-case clock regression, 48-case initial matrix and 32-case shape sweep at printed precision. The review also checked the combined CSV against its two source summaries and verified the draft's reported timings and rankings. The [comparison figures](report/HiPEAC_Initial_Matrix_Figures.pdf) render identically to the reviewed figure set.

## Current status

- [x] W1-01: PC environment, original builds and first bounded DDR4 correctness checks recorded on the Ekin PC.
- [ ] W1-04: Complete the four-profile parameter and transfer-equation audit. Ekin collection, the clock-period check and the host-copy dimensional trace are complete. Physical parameter provenance and the intended dynamic transfer-energy model remain open.
- [x] W1-06: Define the initial two-size, two-bank matrix and repeatable result collection.
- [x] W2-03: Initial functional smoke checks complete for all three kernels on LPDDR4, GDDR5 and HBM2.
- [x] Apply the activation-energy correction, clean rebuild and pass the four-profile parameter diagnostic on the Ekin PC.
- [x] Rerun the 12 small workload cases and compare timing, traffic, verification evidence and energy; 12/12 passed on the Ekin PC.
- [x] Apply the clock-period correction, cleanly rebuild on Ekin and pass the eight-row parameter comparison.
- [x] Rerun the 12 workloads with both energy corrections and compare them with the first-fix captures.
- [x] Reproduce the 36-case size and bank-count pilot on Ekin.
- [x] Capture the 12 additional Ekin cases at 65,536 outputs and 64 banks to complete the initial 48-case matrix.
- [x] Prepare the initial results draft and comparison figures.
- [x] Prepare and validate the 32-case GEMV and GEMM shape sweep locally.
- [x] Capture and compare the 32 shape-sweep cases on Ekin.
- [x] Review the PC checkpoint, including raw evidence, source/build provenance and study documents.
- [ ] Reproduce the PC reference on Xavier NX and Orin NX.
- [ ] Complete the paper.

## Findings to carry forward

1. The audited DDR4, LPDDR4 and GDDR5 parameter classes use a fixed typical rank bandwidth of 25.6 GB/s; HBM uses 285 GB/s. Equal copy times for DDR4/LPDDR/GDDR are therefore possible by construction. These defaults must be documented and audited before physical-device conclusions.
2. The host-copy equation divides bytes by aggregate rank bandwidth. It uses a 1024^3 conversion although the printed label says GB/s; retain this behavior for baseline reproduction and document the unit convention.
3. Memory timing files and simulator geometry are separate inputs. The first checks deliberately keep the same simulator geometry; they are not capacity-matched physical product configurations.
4. AXPY and GEMM do not print an explicit success message and can return zero after a numerical mismatch. Inspect the output, verification markers and expected statistics.
5. Jetsons reproduce a simulator on ARM; they do not validate predictions against physical PIM hardware.

## Next session

Preserve the Ekin shape capture with the earlier PC results and use the completed matrix as the reference for Jetson reproduction. Physical profile provenance and the intended dynamic transfer-energy model remain open.
