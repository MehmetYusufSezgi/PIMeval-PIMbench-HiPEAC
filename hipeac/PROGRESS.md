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
- Working fork: https://github.com/MehmetYusufSezgi/PIMeval-PIMbench-HiPEAC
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

## Current status

- [x] W1-01: PC environment, original builds and first bounded DDR4 correctness checks recorded on the Ekin PC.
- [ ] W1-04: Complete the four-profile parameter/provenance and transfer-equation audit.
- [ ] W1-06: Define the full size/resource comparison matrix and repeatable result collection.
- [ ] W2-03: Verify all three kernels on LPDDR4, GDDR5 and HBM2 before larger experiments.
- [ ] Main experiments, report and late Jetson reproduction.

## Findings to carry forward

1. The audited DDR4, LPDDR4 and GDDR5 parameter classes use a fixed typical rank bandwidth of 25.6 GB/s; HBM uses 285 GB/s. Equal copy times for DDR4/LPDDR/GDDR are therefore possible by construction. These defaults must be documented and audited before physical-device conclusions.
2. The host-copy equation divides bytes by aggregate rank bandwidth. It uses a 1024^3 conversion although the printed label says GB/s; retain this behavior for baseline reproduction and document the unit convention.
3. Memory timing files and simulator geometry are separate inputs. The first checks deliberately keep the same simulator geometry; they are not capacity-matched physical product configurations.
4. AXPY and GEMM do not print an explicit success message and can return zero after a numerical mismatch. Inspect the output, verification markers and expected statistics.
5. Jetsons reproduce a simulator on ARM; they do not validate predictions against physical PIM hardware.

## Next session

Run the same small cases on the three remaining profiles using REPRODUCE.md. Save the raw output inside hipeac/results/, check verification and copied-byte totals, then add a dated result entry before selecting larger workloads.
