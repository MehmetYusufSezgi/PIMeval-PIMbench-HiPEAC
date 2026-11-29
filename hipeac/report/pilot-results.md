# Bank-level pilot results

We evaluated PIMeval’s LPDDR4 and GDDR5 profiles against DDR4 and HBM2 for bank-level PIM. The initial pilot host matrix covered 48 configurations across four memory profiles, three INT32 workloads, two problem sizes, and two bank counts. We report modeled host-copy time, PIM-command time, and command energy as separate metrics.

## Experimental setup

The initial matrix uses 32,768 or 65,536 elements for AXPY and the same row counts for GEMV and GEMM. GEMV uses a fixed inner dimension of 64. GEMM uses a fixed inner dimension of 32 and produces eight columns. Each workload runs with 64 and 128 banks per rank. All runs use one rank, 32 subarrays per bank, 1,024 rows per subarray, 8,192 bit columns per subarray, and four simulator threads. The bank-count change also changes logical modeled capacity from 4 GiB at 128 banks to 2 GiB at 64 banks. All 48 cases passed the verification, traffic, and command-count checks.

## Energy corrections and verification

The original LPDDR4 and GDDR5 activation-energy formulas used the precharge interval `tRP` for the `IDD0` term. Using the active interval `tRAS` restored the identity that activation and precharge energy sum to the combined term. A separate unit error affected all four profiles. The activation, precharge, and combined formulas used cycle counts directly where the energy calculation requires elapsed time. We multiplied by the clock period `tCK` to convert cycles to nanoseconds before interpreting the result as picojoules.

The clock audit passed all eight profile and clock-period checks. All 12 bounded workload regressions with both fixes passed, and the command-energy changes agreed with the predicted changes in the activation and precharge terms. Figure 3 shows the effect across the small verification workloads. In GDDR5 GEMM, modeled PIM-command energy went from −142.302 µJ to 140.371 µJ after the cycle-count fix, then to 99.489 µJ after the clock-period fix. The selected HBM2 profile has a 1 ns clock period, so its command energy matched the preceding stage at the reported precision.

## Memory profile comparison

Across the 12 matched workload and geometry combinations, LPDDR4’s modeled command time was 46.5–47.2% lower than DDR4’s. GDDR5’s was 70.3–72.2% lower, and GDDR5 had the lowest modeled command time and command energy in every combination. HBM2 had the lowest sum of copy and command times in every combination. Figure 1 shows the timing breakdown for the larger workloads at 128 banks.

| Profile | GEMV copy time (µs) | GEMV command time (µs) | Sum (µs) |
| --- | ---: | ---: | ---: |
| DDR4 | 619.888 | 136.740 | 756.628 |
| LPDDR4 | 619.888 | 72.346 | 692.234 |
| GDDR5 | 619.888 | 38.569 | 658.457 |
| HBM2 | 55.681 | 61.688 | 117.369 |

For this GEMV case, GDDR5 has the lower modeled command time, while HBM2’s shorter modeled copy time determines the ranking by their sum. The configured rank-bandwidth values are 25.6 for DDR4, LPDDR4, and GDDR5 and 285 for HBM2. The copy model scales time inversely with this value at a fixed payload and rank count, with a binary conversion of the bandwidth input.

## Bank count and workload size

Halving the bank count from 128 to 64 increased modeled command time by 1.90–1.98× at the smaller size and 1.95–1.99× at the larger size (Figure 2). At each fixed size, the copy times matched at printed precision because the payload and rank count agreed. The smaller workload at 64 banks and the larger workload at 128 banks both use two regions per core. Their command times matched at printed precision for every workload and profile. The larger workload at 64 banks uses four regions per core, and its command times agree with the extrapolation from one and two regions within 0.002 µs.

## Workload-shape sensitivity

We extended the pilot comparison at 32,768 rows and 128 banks. For GEMV, we tested inner dimensions of 16, 64, and 256. For GEMM, we tested inner dimensions of 8, 32, and 128 at eight output columns, then tested output widths of two, eight, and 32 at inner dimension 32. The two GEMM sweeps share the same control shape. All 32 cases passed across the four profiles, and the eight repeated controls matched the initial pilot host matrix at printed precision.

The profile rankings held for all eight shapes. GDDR5 had the lowest modeled command time and command energy, while HBM2 had the lowest sum of modeled copy and command times under the configured bandwidths. LPDDR4 command times were 46.5–46.8% lower than DDR4’s, and GDDR5 command times were 70.3–71.0% lower.

A 16× increase in the inner dimension raised modeled command time by 15.70–15.72× for GEMV and 15.64–15.67× for GEMM. The output payload stayed fixed, so modeled copy time rose by approximately 15.12× and 14.33×, respectively. Increasing GEMM output width from two to 32 columns at inner dimension 32 multiplied both transfer directions and the command count by 16, and the modeled times increased by approximately the same factor. This follows the benchmark’s column-by-column implementation, which streams the left matrix for every output column.

## Scope of the results

The rankings apply to the selected simulator profiles, workload shapes, and bank-level configuration. The copy-plus-command sum represents the two modeled components. Simulator wall time includes host execution and verification and is recorded separately. The host-copy dynamic energy term multiplies event energy by elapsed time, giving it units of mJ·ms. We retain the reported copy energy as a diagnostic. Claims about absolute hardware energy require physical provenance for the profile parameters and a resolved dynamic transfer-energy model.

## Data and figure sources

[Figures 1 and 2](HiPEAC_Initial_Matrix_Figures.pdf) use the [combined matrix](../results/host-b/size-bank-matrix-2026-11-05.csv), which identifies the two pilot host captures for all 48 rows. Figure 3 uses the original and first-fix columns from the [first-fix summary](../results/host-b/20261102T040725003575Z-energy-regression/summary.csv) and the final column from the [clock regression](../results/host-b/20261105T041851710339Z-clock-energy-regression/summary.csv). The shape comparison uses the [pilot host shape summary](../results/host-b/20261106T040600853459Z-shape-sweep/summary.csv). The [evidence notes](../EVIDENCE.md) indexes the project records and profile audit.
