# HiPEAC progress log

## Scope and baseline

- Main study: evaluate LPDDR4 and GDDR5 with DDR4 and HBM2 references.
- Initial PIM architecture: bank-level PIM.
- Workloads: AXPY, GEMV and GEMM, with deterministic bounded INT32 inputs.
- Jetson host reproduction is outside the required scope, following the user decision on 17 November 2026.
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
- [ ] W1-04: Complete the four-profile parameter audit. Ekin collection and the clock-period check are complete; physical parameter provenance remains open. The transfer-energy concern is documented but deferred by the user's November 17 decision.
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
- [x] Retire Xavier NX/Orin NX host reproduction from the required scope (user decision, 17 November).
- [ ] Complete the paper.

## Findings to carry forward

1. The audited DDR4, LPDDR4 and GDDR5 parameter classes use a fixed typical rank bandwidth of 25.6 GB/s; HBM uses 285 GB/s. Equal copy times for DDR4/LPDDR/GDDR are therefore possible by construction. These defaults must be documented and audited before physical-device conclusions.
2. The host-copy equation divides bytes by aggregate rank bandwidth. It uses a 1024^3 conversion although the printed label says GB/s; retain this behavior for baseline reproduction and document the unit convention.
3. Memory timing files and simulator geometry are separate inputs. The first checks deliberately keep the same simulator geometry; they are not capacity-matched physical product configurations.
4. AXPY and GEMM do not print an explicit success message and can return zero after a numerical mismatch. Inspect the output, verification markers and expected statistics.
5. Jetsons reproduce a simulator on ARM; they do not validate predictions against physical PIM hardware.

## Next session

Updated November 20: prepare a focused upstream pull request for the two author-confirmed energy corrections and a small regression diagnostic. Preserve all existing captures, resolve or explicitly exclude the failing benchmark checks, establish VGG reference fixtures, and scale the verified workloads beyond compatibility sizes. Jetson reproduction is outside the required scope, and the third energy concern remains deferred.

## 2026-11-17 — Expanded architecture/profile compatibility pilot

Completed two new captures spanning 12 workloads, four launcher architectures
(BitSIMD-V, BitSIMD-V-AP, Fulcrum and bank-level) and four memory profiles.
All 192 cases passed the recorded upstream verifier-output checks and model
availability screening. Both captures include clean build evidence, commands,
profiles, hashes, environment, logs, CSV and JSON validation. The 12 original
bank-level controls match the archived corrected baseline at printed precision.
Cross-profile traffic and command counts agree for each architecture/workload.

See [findings and pending coverage](findings/architecture-sweep-2026-11-17.md).
This is a bounded compatibility pilot; 11 PIMbench applications, other library
targets, microbenchmarks and general functional tests remain unrun in this
expansion. Verifier limitations and weak default inputs are documented explicitly.
Jetson reproduction is no longer required by the study scope.

## 2026-11-17 — Transfer-energy concern deferred

The user is not convinced by the third, host-copy dynamic-energy concern and
has asked to set it aside. Retain a brief note and the existing audit evidence
for future reference; no correction or further investigation is required in the
current scope. This decision does not validate or resolve the formula. The two
activation/precharge corrections remain separate, validated findings.

## 2026-11-17 — Activation sign interpretation audited

Traced split and combined energy getters through every simulator consumer and
statistics reporting. Background subtraction is intentional, but no compensation
for the LPDDR/GDDR split-versus-combined discrepancy was found. An isolated build
of untouched upstream produced negative final GDDR5 broadcast command energy.
A first-correction-only comparison passed 32 numerical cases and 16 paired
algebra/timing checks. See [audit](findings/activation-sign-audit-2026-11-17.md).
This confirms internal accounting behavior, without claiming physical calibration
or knowledge of author intent. No further energy-model changes were applied.

## 2026-11-18 — Remaining-application audit and stronger verification

The user reported emailing the authors about the first two energy issues, then
authorized continuing experiments with the same evidence collection. No reply is
recorded here; no external message was sent by the assistant. The third energy
concern remains deferred.

- All 11 previously unrun stock PIMbench executables built successfully.
- [Remaining pilot](results/20261118T061836588681Z-remaining-pilot/README.md):
  192 attempted, 144 verification passes, 48 failures. Brightness, histogram,
  image-downsampling and triangle count passed all deterministic fixture cases.
  The general functional suite passed 16/16, but its performance-model warnings
  exclude its modeled metrics. Its random seed/vectors were not saved.
- [Follow-up](results/20261118T062113517918Z-followup-remaining-pilot/README.md):
  64 attempted, 48 verification passes, 16 AES reference failures. The bounded,
  instrumented filter PIM pipeline passed thresholds selecting none/some/all.
- Independent harnesses exposed k-means and random-forest output discrepancies
  in all 16 configurations each. AES PIM agrees with upstream CPU and round trips,
  but both implementations' ciphertext differs from OpenSSL AES-256-ECB in all
  16 follow-up cases. These benchmarks are flagged, not ranked or silently fixed.
- VGG13/16/19 are build-checked only; end-to-end reference fixtures remain pending.
- Both captures preserve builds, commands, profiles, source/binary/fixture hashes,
  raw logs, statuses, failed and successful CSV rows, JSON validation/completion
  and exact runner/harness source. All 256 logs were independently reviewed;
  deterministic passing groups match traffic/command counts across profiles.

See [detailed findings](findings/remaining-benchmarks-2026-11-18.md) and the
[23-application inventory](findings/benchmark-coverage-2026-11-18.json). No simulator
or upstream benchmark algorithm was changed. The filter adapter explicitly skips
the stock host postprocessing and 4 GiB scratch allocation; it is not a complete
application benchmark. Current next work is to resolve/exclude failing kernels,
define full-network VGG references, and scale the verified subset.

## 2026-11-20 — Author confirmation and planned upstream contribution

The user supplied Farzana's reply to the email about the two energy issues.
The author explicitly confirmed both findings and the proposed corrections:

- Activation, precharge and combined activation/precharge energy getters omit
  the tCK multiplier in all four DRAM classes, so their original outputs do
  not have the intended pJ units.
- LPDDR/GDDR activation energy uses tRP where it should use tRAS.

The author reported already having both fixes in an internal copy, invited a
pull request for review/merge, and otherwise planned to push after Thanksgiving.
This is correspondence supplied by the user, not an independently retrieved
email or verification of the internal copy. The November 17 public-source
inspection remains recorded in [the upstream check](findings/upstream-energy-check-2026-11-17.md).

We drafted an acknowledgment stating that Mehmet would open a pull request later
today. No pull request, new commit or push has been made by the assistant. The
planned upstream scope is just the two corrections and a small regression check;
study captures and unrelated benchmark findings should stay out of that PR.
The author's confirmation concerns those two implementation errors, not physical
calibration, the separate benchmark discrepancies or the deferred third concern.

## 2026-11-20 — Radix-sort pilot versus paper scale

Rechecked all 16 archived radix-sort commands: every run used `-n 1024 -v t`.
The executable's default is 2048, so this was an explicitly reduced compatibility
case. Simulator wall times were approximately 0.064–0.115 seconds; analytical
PIM-command time is recorded separately and excludes host reshuffling work.

The [IISWC paper, Table I](https://www.cs.virginia.edu/venkat/papers/iiswc2024.pdf)
lists 67,108,864 radix-sort elements. The
[extended TACO paper, Table 1](https://www.cs.virginia.edu/~av6ds/papers/taco2026a.pdf)
lists 134,217,728, which is 131,072 times the pilot size. Its radix-sort discussion
places counting on PIM and reshuffling on the host. The existing pilot must not
be presented as reproduction of either paper-scale performance experiment.
No larger radix-sort run has been executed during this comparison. A size sweep
with separately identified host and modeled PIM timing remains pending.

## 2026-11-20 — Records checked against the last commit

Last commit remains `6cf3c05` (GEMV/GEMM shape-sweep PC checkpoint). All four new
architecture/application capture directories have their expected 448 total
case records and per-case commands, logs and exit statuses. The isolated sign
audit separately records 32 verified broadcast cases and paired comparisons;
the DDR/HBM getter follow-up is saved in the same audit directory. Source/build
provenance, reproduction scripts, findings and coverage limitations are indexed
above. The author confirmation and radix scale clarification were added in this
records check. These project changes are still local and uncommitted; local
Codex configuration directories and start_codex.sh are separate untracked files.

## 2026-11-21 — Paper-scale study setup

- Scope agreed: extend the published DDR4/HBM comparison to LPDDR4 and GDDR5. Use the paper's workload sizes, data types and datasets where specified. Include bit-serial, Fulcrum and bank-level PIM where evaluated, and record the DDR main evaluation separately from the matched-capacity DDR/HBM comparison in Section 10.
- Source checkpoint: `6cf3c053c68c95d2f11441081014047da9a26866`. The reference is the local `HiPEAC.pdf`, the June 2026 ACM TACO article *Characterizing Digital DRAM PIM through Modeling and Benchmarking*, SHA-256 `6d692f1e4a4b443a1687b41d895b0f3e7215a5f9404fd6a9d425c7da44d2a82e`.
- `git worktree add --detach .hipeac-paper-scale 6cf3c05` failed because the repository's Git metadata is read-only in this environment. Created an isolated source snapshot with `git archive 6cf3c05 | tar -xf - -C .hipeac-paper-scale`. The existing branch and pilot captures were preserved.
- Checked host resources with `free -h` and `df -h .`. At setup, the host reported 30 GiB RAM, 27 GiB available and 119 GiB free disk. These are host observations, and the process memory limit is unverified.
- Table 1 gives workload inputs, Table 2 gives the 80 GB main DDR configuration, and Section 10 gives the separate 128 GB matched-capacity bank-level comparison. The launcher exposes rank, bank, subarray, row and column controls. Its two BitSIMD targets still need to be mapped to the paper's bit-serial configuration.
- Next, map the published experiments to source entry points, argument values, datasets and profile files. Record any missing settings and any workloads with unresolved reference discrepancies. Measure peak RAM and wall time on representative runs before choosing concurrency. No paper-scale benchmark was run during setup.

## 2026-11-21 — First paper-scale runs and source audit

- Built the optimized simulator from the isolated checkpoint with `make -C .hipeac-paper-scale/libpimeval -j4`. Built the paper workloads from the same snapshot. Fourteen additional executables built successfully, with per-executable logs and statuses in [the build capture](results/20261121-paper-benchmark-builds/).
- Mapped Table 1 to executable flags, and checked the checked-in TACO profiles and architecture IDs. The Python launcher rejects ten ranks. Running the executable directly with `PIMEVAL_*` settings applies and prints the ten-rank Table 2 geometry. The variant mappings are BitSIMD-V-AP, Fulcrum and bank-level.
- [AXPY](results/20261121-paper-scale-axpy/summary.csv): all 12 cases passed at 263,435,456 INT32 elements across four memory profiles and three PIM architectures. All transferred 3,161,225,472 bytes and issued one scaled-add command. Wall time was 9.60–14.15 seconds, and peak RSS was about 6.9–7.1 GiB. These runs use the same 80 GiB geometry for all profiles. Checked-in GDDR5 represents 256-bit GDL.
- [128 GiB bank-level AXPY](results/20261121-paper-scale-axpy-128gib/): four more passes with 16 ranks, the same bank count across profiles, and 4,096 rows per subarray throughout. This is a controlled extension at the capacity stated in Section 10. The exact authors' experiment configuration is unverified.
- [GDDR5 sensitivity](results/20261121-axpy-gddr-gdl-sensitivity/summary.csv): the committed bank-level model uses `BL × device_width` for GDL. Changing GDDR5 from BL 8 to BL 16 yields 512-bit GDL and passes the full AXPY verification. Modeled command time changes from 0.231682 ms to 0.154507 ms. Modeled copy time stays at 11.500471 ms and reported copy energy stays at 42.091761 mJ. This is a documented burst-length sensitivity, with exact author-profile provenance still open.
- [GEMV](results/20261121-paper-geometry-gemv/summary.csv): 12/12 checks passed at the Table 1 per-matrix shape of 4,096 × 4,096. The stock executable processes one matrix per invocation. The paper's 1K-matrix execution arrangement is still open.
- [k-NN](results/20261121-paper-size-knn/): all 12 checks passed at the published training size of 6,710,886 2D points. Used the repository defaults of 20 test points and 5 neighbors. The paper's exact query set and neighbor count are unverified.
- The [workload mapping](findings/paper-workload-mapping-2026-11-21.md) identifies remaining input and correctness blockers. Vector add needs at least 40 GiB of live allocations, prefix sum's stock verifier overflows its INT32 accumulator, and linear regression needs a wider and stronger fitting reference at this scale. The SuiteSparse triangle dataset was identified, but the published archive was inaccessible in this environment. BFS, PageRank and ResNet implementations were not found in the checkpoint or the public upstream PIMbench listing.
- [GEMM sizing probes](results/20261121-gemm-eight-column-calibration/): one- and eight-column DDR4 bank-level runs used the published 16,384 rows and inner dimension 4,096. Both passed the stock verifier. Wall times were 6.62 and 50.34 seconds, with peak RSS about 0.51 GiB. Command count and transferred bytes scaled exactly by eight. Extrapolating the measured marginal wall time gives roughly 28 hours for one stock 16,384-column configuration on this host. This is a scheduling estimate based on reduced output widths, and full-shape execution remains outstanding.
- [Full-size radix probe](results/20261121-paper-scale-radix-probe/): the stock DDR4 bank-level run at 134,217,728 elements and four threads reached the 300-second probe limit (exit 124) before printing statistics or verification. The shorter [resource calibration](results/20261121-radix-resource-calibration/) verified 1,048,576 elements at both four and twelve threads, in 80.83 and 44.66 seconds respectively. Linear size scaling from the twelve-thread measurement suggests about 95 minutes per case, with unknown scaling at full size. Wall times were measured during overlapping campaigns and are resource estimates. The paper-scale probe's time output is empty because the timeout terminated the timing wrapper along with the target.
- The [single-matrix GEMV](results/20261121-gemv-gddr-gdl-sensitivity/) and [paper-size k-NN](results/20261121-knn-gddr-gdl-sensitivity/) GDDR5 BL16 cases also passed under the same workload limitations as their original matrices.
- [DDR4 bank-level GDL sweep](results/20261121-axpy-ddr-gdl-sweep/summary.csv): five AXPY runs at 263,435,456 elements, fixed at 16 ranks and 128 banks per rank, all passed. GDL widths of 64, 128, 256, 512 and 1,024 bits gave 1.014306, 0.528080, 0.284967, 0.163413 and 0.102671 ms modeled command time, respectively. All cases issued one command and transferred 3,161,225,472 bytes. This is the AXPY portion of a width sensitivity comparison using the checked-in model and a BL-only parameter change.
- At 4,194,304 elements the radix resource calibration hit its 120-second limit at both four and twelve threads. Treat the one-million-element timing extrapolation as a planning estimate.
- Validated that the 80 GiB and 128 GiB AXPY sweeps, single-matrix GEMV, and k-NN each preserve transfer volume and command count across profiles within every architecture. The recorded output uses simulator models and separately measured host wall time.
- [Linear regression resource check](results/20261121-paper-size-linear-regression/): built a separate driver from stock source with long-double fitting intermediates and exact checks on the four sums. The PIM API calls and stock input generator are identical to the original. The 1,073,741,824-point DDR4 case timed out after 300 seconds at four threads and peaked at 24,810,660 KiB RSS. It ran alongside smaller probes. The broader loop was interrupted with status 130 during its next LPDDR4 case to avoid repeating the high-memory run without a completed baseline. The verifier control at 1,048,576 points passed. A 12-thread DDR4 retry uses a 28 GiB virtual memory ceiling and records timing even on timeout.
- [GEMM analysis-mode calibration](results/20261121-gemm-analysis-mode-calibration/): stock PIMeval analysis mode skips functional computation and data copying while collecting modeled statistics. At eight columns it reported the same modeled traffic, timing, energy and command totals as the verified functional run. The initial parser classified the expected analysis-mode warning as a failed model-completion check. The corrected [128-column probe](results/20261121-gemm-analysis-128-column-calibration/) completed in 3.42 seconds and reported 1,048,704 commands. Analysis-mode outputs are modeled evidence and require separate functional checks.
- [Linear regression 12-thread retry](results/20261121-linear-regression-12-thread-retry/summary.csv): full published point count on DDR4 bank-level passed all four integer sums and the expected coefficients. Elapsed time was 167.22 seconds and peak RSS was 26,121,924 KiB (24.91 GiB). The input uses the stock deterministic generator with identical X and Y. The test adapter and its build command are archived under the initial resource check. Remaining profiles and architectures can be run sequentially using the same validated adapter and archived extension runner.
- [Full-shape DDR4 GEMM](results/20261121-paper-scale-gemm-modeled-ddr4/summary.csv): analysis-mode run completed at 16,384 × 4,096 by 4,096 × 16,384, with 134,234,112 modeled PIM commands. The run took 71.99 seconds and peaked at 3,153,280 KiB. Numerical verification exists for the reduced-width functional controls. The full-shape cases measure the model.
- [Radix analysis-mode control](results/20261121-radix-analysis-mode-control/): the archived diagnostic keeps the stock PIM calls and supplies bucket counts independently to the host reshuffle. At 1,048,576 elements, DDR4 bank-level modeled totals exactly match the verified stock run. The output matches host sort and is verification of the host reconstruction. PIM analysis mode skips the actual PIM computation. The paper-scale modeled sweep uses 134,217,728 elements.
- [Vector modeling controls](results/20261121-vector-analysis-mode-controls/): vector add and prefix sum use the stock PIM operation and copy sequences. The offline driver avoids allocating host data buffers in analysis mode. At 1,048,576 elements, matching DDR4 functional and model captures had identical modeled totals for both workloads on all three architectures. This allows modeling at the published sizes despite the stock vector-add RAM requirement and the prefix-sum input/accumulator issue.
- [Benchmark correctness follow-up](findings/paper-workload-mapping-2026-11-21.md): isolated diagnostic changes reproduced the AES CPU known-answer vector and resolved the bounded random-forest and k-means fixture discrepancies. These diagnostic changes are archived separately from the pinned source. They are insufficient to rank the three full paper workloads.
- [Full-shape GEMM modeled matrix](results/20261121-paper-scale-gemm-modeled-extension/summary.csv): all 12 profile/architecture cases completed, including the separately captured DDR4 bank-level control. Every case reports 4,399,120,252,928 bytes and 134,234,112 commands. The stock implementation streams the left matrix for each output column, so this establishes the stock call trace at the paper shape. The [GDDR5 512-bit sensitivity](results/20261121-paper-scale-gemm-modeled-gddr512/) also completed.
- [Full-count modeled radix matrix](results/20261121-paper-scale-radix-modeled/summary.csv): all 12 cases completed at 134,217,728 elements, with the host reshuffle checked against a sort reference. Bank-level and Fulcrum report 2,052 commands and 2,147,500,032 bytes. Bit-serial reports 2,080 commands and 2,147,622,912 bytes because the prefix-sum sequence depends on layout. Counts and traffic match across profiles within each architecture. The stock full-size functional run remains outstanding.
- [Repeated GEMV modeled matrix](results/20261121-paper-size-gemv-modeled/summary.csv): all 12 cases completed for 1,024 calls on 4,096 × 4,096 matrices. A single-call model control matches the stock verified single-call totals exactly. The repeated driver issues the whole stock command sequence and copies on every invocation. Each case reports 4,195,328 commands and 68,736,253,952 bytes. Independent invocations with copies each time are a documented interpretation of the paper's 1K workload.
- Modeled AXPY command time at the 80 GiB geometry was 47.4% lower than DDR4 on LPDDR4 and 72.6% lower on stock GDDR5 for bank-level PIM. Fulcrum was nearly flat across all four profiles. In the bit-serial model, LPDDR4 was 10.9% faster than DDR4 and GDDR5 was 7.5% slower. HBM2 had the lowest sum of modeled copy and command time for every AXPY architecture.
- The first [vector modeling attempt](results/20261121-paper-scale-vector-modeled/) hit `std::bad_alloc` at the 27 GiB virtual memory ceiling for the DDR4 paper-size vector-add case. Peak RSS was 26,350,384 KiB. Stopped the loop and kept the capture. The retry uses an isolated library variant that suppresses backing byte-vector allocation only in functional-device analysis mode. Allocation geometry and modeled copy/command paths remain active, and bounded stock comparisons are required before using the full-size figures.
- [Full-scale vector-add and prefix-sum models](results/20261121-vector-model-storage-retry/full-scale/): 12/12 model completions for each workload at 2,147,483,648 and 1,073,741,824 INT32 elements. All six bounded checks with the storage-only change matched stock verified modeled totals. The full-size DDR4 bank-level vector add used about 1.50 GiB peak RSS after suppressing analysis-only backing data. Full-size functional vector behavior remains unverified, and the comparison CSV labels both workloads as modeled.
- [Instruction-fusion control](results/20261121-gemm-scaled-add-fusion-control/): an isolated eight-output-column GEMM variant replaces each MulScalar/Add pair with ScaledAdd. All four bank-level profiles passed numerical checks. DDR4 command count fell from 65,544 to 32,776 at unchanged transfer volume and modeled command time fell from 12.386838 to 6.482700 ms (1.91×). The checkpoint's experimental `pimFuse` function executes the original API sequence, and its fused-statistics routine is a stub. This separate ScaledAdd control therefore does not reproduce the authors' exact Section 9 optimization setup. No public SALP toggle was found in the inspected checkpoint.
- The 128 GiB bank-level comparison now has four completed profiles each for AXPY, repeated GEMV, GEMM, radix sort, vector add, prefix sum, k-NN, linear regression, and the filter-by-key PIM phase. Its separate assumptions and source captures are in the [combined comparison CSV](results/paper-scale-comparison-2026-11-21.csv). The 128 GiB radix and linear-regression trace drivers omit host reshuffle and fitting, respectively, and reproduced their ten-rank DDR4 controls' modeled totals before extending the geometry.
- The [filter-by-key PIM phase](results/20261121-paper-size-filter-pim-modeled/) completed 12 ten-rank and four 16-rank modeled runs at 2,147,483,648 pairs. The stock UINT64 comparison uses `key < 10` over the range [0,999], consistent with about 1% selectivity. Three bounded bitmap checks passed and matched the modeled control totals. The large host gather and its scratch allocation are outside these captures.
- The [128 GiB GDDR5 sensitivity](results/20261121-bank-128gib-gddr512/) replayed eight matched bank-level cases using the BL16, 512-bit setting. All eight completed under their original functional or analysis evidence basis.
- For AES, a known-answer block and round trip passed on all three PIM architectures after an isolated diagnostic selects the second half of the round key on odd rounds of encryption and decryption. The first encryption fixture had omitted stock scratch key initialization and was archived as a fixture failure. The seeded fixture matches OpenSSL. The checkpoint's stock AES stays excluded from correctness and ranking claims. The corrected model run separately follows the tested diagnostic and omits actual host-side S-box processing time.
- The user confirmed the repository and supplied PDF are the complete artifact set available to the study. Exact reproduction remains open for the missing BFS/PageRank/ResNet implementations, the paper-scale BMP input, the batched VGG-16 assets, and workloads with unresolved benchmark behavior or author settings. The public triangle-count source was identified, but the archive remains inaccessible from this shell.
- The corrected AES bank-level encryption model reached 300 seconds at the published 1 GiB input plus the stock 16-byte padding block. Peak RSS was 569,836 KiB. The broader retry loop was interrupted during the next profile. The 16 MiB scale probe completed for all three architectures in 24.26 seconds (bank-level), 25.26 seconds (Fulcrum), and 1.15 seconds (BitSIMD-V-AP). The full-size bit-serial-only retry records both encryption and decryption and retains the corrected-model label.
- The [DDR4 GDL width sweep](results/paper-scale-gdl-sweep-2026-11-21.csv) now covers nine workloads at 128 GiB and 64, 128, 256, 512, and 1,024 bits. All 45 cases completed and preserved each workload's commands and transfer volume. From 64 to 1,024 bits, modeled command time improved 9.88× for AXPY, 9.89× for vector add, 1.06× for GEMV and 1.28× for GEMM. This controls size and bank count in the checked-in model using burst length to sweep GDL.
- The [512-bit GDDR5 filter-by-key sensitivity](results/20261121-bank-128gib-gddr512/filter-by-key/) completed, bringing the 128 GiB sensitivity series to nine cases.
- The full ten-rank linear-regression extension passed all 12 configurations at 1,073,741,824 points with the archived wide-reference driver. A separate integer formula using the known periodic fixture independently confirmed the four sums in all 12 logs. Wall times were 167.22–209.28 seconds and peak RSS was 25,204,048–26,124,332 KiB.
- Validated all 144 rows in the [combined comparison CSV](results/paper-scale-comparison-2026-11-21.csv). There are 108 ten-rank cases across nine workloads, three architectures, and four DRAM profiles, plus 36 bank-level cases at 128 GiB. Every matched group preserves command count and transfer volume across profiles. The raw logs confirm the requested geometry, architecture and memory protocol, and contain no missing-model diagnostics. Each row states its evidence basis and qualification.
- In the ten-rank bank-level comparison, LPDDR4's modeled command time is 17.5–47.4% lower than DDR4 across the nine included workload traces. The checked-in GDDR5 profile's modeled command time is about 3.8% higher than DDR4 for repeated GEMV, while it is about 72.6% lower for AXPY and vector add. Model rankings depend on workload and architecture.
- The [corrected AES bit-serial extension](results/20261121-aes-corrected-model/full-bitserial-extension/) completed all four encryption and four decryption models at 1,073,741,824 input bytes plus 16 bytes of stock padding. The first encryption control is in [its original capture](results/20261121-aes-corrected-model/full-bitserial/encrypt/). The modeled encryption cases report 4,124 commands and 2,147,483,680 host transfer bytes, and the resident-ciphertext decryption cases report 6,308 commands. Verified one-block functional controls match the one-block model totals for both phases. Full-size comparisons use the corrected diagnostic and analysis mode. Full-size bank-level and Fulcrum AES remain open.
- Closed this run with 144 matched comparison configurations, 45 DDR4 GDL-width cases, and nine 128 GiB GDDR5 512-bit sensitivity cases. The [workload mapping](findings/paper-workload-mapping-2026-11-21.md) records the missing artifacts, correctness gaps, and narrower interpretations that limit full TACO reproduction. The existing branch still points to `6cf3c05`; no commit, reset, or push was made.

## Ten-rank DDR4 configuration files

Added `PIMeval_Bank_Rank10.cfg`, `PIMeval_BitSerial_Rank10.cfg`, and `PIMeval_Fulcrum_Rank10.cfg` under `configs/taco`. They use the paper's Section 6 DDR4 geometry and the existing TACO DDR4 memory profile. Verified each through the isolated AXPY executable with `-c configs/taco/PIMeval_<architecture>_Rank10.cfg -l 1024 -v t` and four simulator threads. All three applied the requested geometry, profile, and target and passed the numerical smoke check.

## Overnight checks

- Skipped workloads with missing paper inputs or implementations as agreed. Deferred benchmark correctness patches and comparison writing.
- [Filter host gather](results/20261121-filter-host-gather/) passed at 1,048,576 and 2,147,483,648 pairs. The standalone diagnostic seeds the stock key distribution, builds the expected bitmap on the host, initializes both flag values, and checks the gathered count and key sum. At paper size it selected 21,474,471 keys with checksum 96,644,760. Gather time was 1,316.997 ms, bitmap preparation 221.472 ms, and cache allocation/preparation 19,662.910 ms. Peak RSS was 25,169,152 KiB. This is a separately measured host stage using a reference bitmap. The existing modeled PIM/copy stage did not feed a bitmap into this run. Stock filter's host code only initialized selected flags, while the diagnostic initializes every flag and keeps the gathered sum observable.
- [Prefix-sum functional checks](results/20261121-prefix-functional/) use the unmodified pinned simulator and the stock horizontal commands. The check uses one reusable host array and alternating zero and one inputs to keep every expected prefix within INT32. It tests the published length of 1,073,741,824 elements against a closed-form oracle.
- The overnight numerical suite also checks the stock bit-serial prefix sequence and chunked vector addition. The bit-serial prefix driver preserves the full vector and every PIM command, then reuses its host array to construct each shifted mask. The vector-add driver checks all 2,147,483,648 outputs in 16 independent chunks of 134,217,728 elements, so its numerical coverage is full-length and its allocation/command sequence differs from the monolithic model.
- A separate filter end-to-end diagnostic uses actual PIM-produced bitmaps in chunks and performs a single full-size host gather. The stock full-size PIM allocation plus host buffers exceeds local RAM. The runner waits for the prefix and addition checks to finish before attempting the filter case, then runs the stock DDR4 bank-level radix-sort baseline with 12 threads. Each case writes a command, timing, output, and a status record.
- All eight paper-size horizontal prefix cases passed across four profiles and the bank-level and Fulcrum targets. The first full-size bit-serial DDR4 case also passed, with 30 PIM adds and 261,993,005,056 transferred bytes. The bounded end-to-end filter preflight verified the actual PIM bitmap and gathered count and sum.
- The sequential [overnight queue](results/20261121-overnight-queue/) waits for the memory-heavy checks before launching the full-size filter diagnostic and stock DDR4 radix control. It regenerates the [functional check index](results/overnight-functional-checks-2026-11-21.csv) after each queued stage.
- All 12 paper-size prefix-sum cases passed, covering three architectures and four profiles. Verified every output and checked the ten-rank geometry and transfer totals. Horizontal cases transferred 8,589,934,592 bytes each. Bit-serial cases transferred 261,993,005,056 bytes each.
- All 12 full-length chunked vector-add cases passed across the same architecture/profile matrix. Each verified 16 chunks and reported 25,769,803,776 transferred bytes, matching the aggregate transfer volume of the earlier monolithic model. The 16 commands are specific to the chunked functional diagnostic.
- The [full-size filter diagnostic](results/20261121-filter-chunked-end-to-end/) passed on ten-rank DDR4 bank-level PIM at 2,147,483,648 pairs. Sixteen functional PIM comparisons filled the bitmap, every returned bit matched its predicate, and the gather selected 21,474,471 keys with checksum 96,644,760. The simulator PIM phase took 57,637.971 ms wall time. The host gather took 2,398.145 ms, with bitmap preparation (682.364 ms) and cache preparation (18,986.891 ms) measured separately. The modeled traffic was 17,448,304,640 bytes. This is a chunked end-to-end diagnostic at the full count, with the original single-allocation case still exceeding host RAM.
- Started the stock DDR4 bank-level radix-sort control at 22:46 local time with 134,217,728 elements and 12 simulator threads. The recorded command uses a four-hour probe limit and a 14 GiB virtual memory cap. The [queue](results/20261121-overnight-queue/) records the exit status and refreshes the results index after completion.

### Overnight completion (22 November, 00:05 local)

- The [stock DDR4 bank-level radix run](results/20261121-radix-functional-ddr4/) completed at 134,217,728 elements and passed the host sort comparison. It took 1 hour 18 minutes 58 seconds, with 7,737,788 KiB peak RSS. Its 2,052 PIM commands and 2,147,500,032 transfer bytes match the previous modeled DDR4 control. The benchmark reported 2,728.246 ms of host reshuffle time, separate from simulator wall time.
- The [overnight index](results/overnight-functional-checks-2026-11-21.csv) has 35 completed checks including controls. The full-size unchunked vector-add and filter allocations remain beyond local RAM. Full functional GEMM remains open at the published output width, with the earlier reduced-width measurements projecting roughly 28 hours for one stock case. Full-size stock radix verification covers DDR4 bank-level only. Workloads with missing author inputs or code, the previously identified correctness patches, and comparison writing stayed deferred.

## Corrected benchmark follow-up (22 November)

- [Random forest](results/20261122-corrected-ml/rf-path-check/) passed all 12 ten-rank cases at 2,000 synthetic trees, and all four [128 GiB bank-level cases](results/20261122-corrected-ml/rf-128gib/). The isolated driver interprets the paper's 2k as 2,000 and uses repository defaults of depth 5 and 10 dimensions. It supplies feature-major buffers, uploads the input features, and uses an equality sentinel that cannot equal the threshold. It independently checks all 64,000 path bits and the final vote. The paper does not identify the exact generated input or these default settings.
- [K-means](results/20261122-corrected-ml/) passed the million-point corrected conditional-select checks across all profiles and architectures. Fulcrum and bit-serial lack a model for this selection command. A [typed-mask variant](results/20261122-corrected-ml/km-typed-model/) converts each Boolean membership mask to INT32 and multiplies coordinates by its 0/1 entries. Both operations have model coverage. The verified 16,384-point controls matched the modeled transfer and command totals across all three targets. The paper-size model uses 134,217,728 two-coordinate points, 20 clusters, the stock generator and two iterations. An independent calculation over the periodic fixture supplies the data-dependent reduction outputs. This is an equivalent masking implementation with a distinct command mix.
- [AES horizontal comparisons](results/20261122-corrected-aes-horizontal/) use the known-answer-verified corrected driver and 1 GiB inputs with the stock padding block. The original horizontal one-case probe was time-limited. The follow-up archives the full-size analysis settings separately from the earlier completed bit-serial matrix. Analysis-mode Fulcrum statistics measure commands and transfers, with actual host S-box compute time outside the capture.
- The [corrected k-means model ledger](results/20261122-corrected-ml/km-typed-model/status.csv) completed 12/12 ten-rank and 4/4 bank-level 16-rank [cases](results/20261122-corrected-ml/km-typed-model/ranks-16/). The direct conditional-select DDR4 functional attempt hit its 15-minute limit. A longer paper-size DDR4 functional control uses the same typed-mask commands as the new model.
- The [isolated AES allocator cache](results/20261122-corrected-aes-horizontal/allocator-check/) caches the first available one-row location and resets it on deletion or rollback. It leaves the first-fit placement rule and the performance equations in place. The original and cached builds produce identical per-command and transfer statistics for DDR4 16 MiB bank-level and Fulcrum encryption and decryption. The allocation address traces also match in 8,192-block checks. This change is in the trace build only. The cached bank-level DDR4 full-size encryption probe completed in 2:46.69. Some initial decryption jobs exceeded the 1.5 GiB address-space cap, and memory retries run with only two workers at a time.
- The [full functional typed-mask DDR4 control](results/20261122-corrected-ml/km-typed-full-functional/) passed at 134,217,728 points and 20 clusters in 20:15.16. Peak RSS was 16,708,084 KiB. Its 598 commands, 45,097,156,608 transferred bytes and printed modeled totals matched the earlier typed-mask model.
- Full-size AES encryption completed for all 12 ten-rank architecture/profile combinations, including the previously archived bit-serial results. The 4 GiB address-space retry passed the first two decryption cases at approximately 1.84 GiB RSS. The [128 GiB bank-level AES extension](results/20261122-corrected-aes-horizontal/allocator-check/ranks-16/) uses the study's chosen 16-rank geometry. Cached-library one-block functional encryption and decryption also passed on both horizontal targets.
- The [parallel-block functional AES control](results/20261122-corrected-aes-horizontal/parallel-block-control/) verified 4,096 independently generated plaintext blocks on all three architectures. Every encrypted byte matched an OpenSSL AES-256-ECB reference, and every recovered plaintext byte matched the input.
- DDR4 and LPDDR4 bank-level and Fulcrum decryption all passed with the higher allocation cap. After the memory-heavy k-means test finished, the remaining GDDR5 and HBM2 decryption cells moved to a four-worker [retry](results/20261122-corrected-aes-horizontal/allocator-check/parallel-retry/). The completed early cases remain in their original ledger.
- Finished the [corrected benchmark comparison](results/corrected-benchmark-comparison-2026-11-22.csv) with 64 passing comparison rows plus the full-size functional k-means control. AES contributed 24 ten-rank and eight 16-rank modeled phase cases. Random forest and k-means each contributed 12 ten-rank and four 16-rank cases. Checked every row against its logged device geometry and all four profiles in each matched group against the same command and traffic totals. Fulcrum's AES host S-box work and exact author datasets/settings are outside the evidence. No stock benchmark or simulator source in the working branch was changed.

## Manuscript draft

- Drafted the IEEE conference paper after completing the agreed evaluation scope. The manuscript includes 208 matched cases across 12 workloads, the separate datapath-width sweep, and the verification limits for the eight deferred workloads. The results section uses model estimates and records where host work falls outside those estimates.
- Generated the bank-level results table and datapath-width figure data from the archived comparison ledgers. Preserved the supplied Overleaf template ZIP and packaged the draft separately. Author names still need confirmation. Local validation covered archive integrity and source consistency. A LaTeX compiler was unavailable for a PDF build.
- Condensed the draft by about 29 percent for the six-page limit, retaining the IEEE layout, result tables, figures, and bibliography. Added a LaTeX check for a seventh output page, including bibliography and floats. Rebuilt and verified the ZIP. The rendered page count still requires a LaTeX build.
- Fixed the Overleaf alignment failure by loading the generated bank-level rows as a macro in the preamble. The table expands the rows directly before its bottom rule. Regenerated the rows, verified bibliography keys and cross-references against the source, and rebuilt the ZIP.
- Added a numbered account of the two simulator energy fixes and three benchmark fixes. The k-means entry covers both membership selection and centroid accumulation. Rebuilt the Overleaf ZIP and added a physical page count to the LaTeX build log alongside the six-page limit check.
- Expanded the manuscript after the Overleaf build rendered four pages. Added the energy-fix regression, matched-workload methodology, cross-architecture ratios, and transfer and rank-count comparisons. Verified the 81 new architecture-table values against the experiment ledgers. The revised rendered page count is pending an Overleaf build.
