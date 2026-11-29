# Clock regression, host-copy audit and size pilot

## pilot host clock regression

The pilot host console reported 12/12 passing with both energy fixes. The regression
used the original four production INIs and compared the new workload logs with
the first-fix captures. Numerical verification, payload bytes, command mix,
modeled timing and copy energy passed. The change in PIM-command energy matched
the predicted activation/precharge correction at the logged precision.

- pilot host run: `hipeac/results/host-b/20261105T041851710339Z-clock-energy-regression`
- First-fix reference: `hipeac/results/host-b/20261102T040725003575Z-energy-regression`
- Evidence: the pilot host console transcript and an independent local rebuild of
  upstream `19ae831ccb522af8e66cad73677655d6e676d764` with both fixes, which
  reproduced all 12 printed command-energy totals. The pilot host run directory
  holds its own raw logs and provenance.

| Memory | AXPY (mJ) | GEMV (mJ) | GEMM (mJ) |
| --- | ---: | ---: | ---: |
| DDR4 | 0.002127 → 0.001376 | 0.067694 → 0.043472 | 0.409705 → 0.263994 |
| LPDDR4 | 0.001127 → 0.000944 | 0.036247 → 0.030365 | 0.219827 → 0.184448 |
| GDDR5 | 0.000706 → 0.000495 | 0.022700 → 0.015904 | 0.140371 → 0.099489 |
| HBM2 | 0.000506 → 0.000506 | 0.016277 → 0.016277 | 0.099491 → 0.099491 |

## Host-copy model audit

The dimensional discrepancy remains unresolved. The study uses modeled command energy for comparisons.

`pimCmdCopy::updateStats()` in `libpimeval/src/pimCmd.cpp` passes payload bytes
to `pimPerfEnergyBase::getPerfEnergyForBytesTransfer()`. The base model computes
`time_ms = bytes * 1000 / (rank_bandwidth * ranks * 2^30)`. Although the
bandwidth label is GB/s, the implementation uses the binary conversion. The
four effective rank-bandwidth labels are 25.6, 25.6, 25.6 and 285 for DDR4,
LPDDR4, GDDR5 and HBM2, respectively. Equal payloads therefore have the same
copy time for the first three profiles at fixed rank count. HBM2's shorter copy
time follows from its bandwidth constant.

For host-to-device and device-to-host copies, the background term uses
`background_power_W * time_ms * chips_per_rank * ranks`, which yields mJ.
The dynamic term multiplies `m_eW` or `m_eR` by the same time and chip/rank
factors. The constructor stores those quantities as event energy in mJ,
converted from `getPjWrite()` or `getPjRead()`. The copy path uses elapsed
time as a multiplier for event energy, giving the dynamic term dimensions
of mJ·ms. Device-to-device uses the same pattern with
`2 * m_eAP`. The smoke and pilot cases have zero device-to-device traffic.

The diagnostic calls the compiled base transfer method for a 1 MiB copy in
each host direction and with one or two ranks. All 16 local observations matched
the code's formula. The numerical dynamic term contributed approximately
0.000084% to 0.000485% of the reported total. The model cancels rank count from
copy energy at fixed payload, as the time has an inverse rank factor and both
energy terms multiply by ranks.

| Profile | Chips/rank | One-rank time (µs) | Two-rank time (µs) | One-rank background term (mJ) |
| --- | ---: | ---: | ---: | ---: |
| DDR4 | 4 | 38.146973 | 19.073486 | 0.010253906 |
| LPDDR4 | 4 | 38.146973 | 19.073486 | 0.008605957 |
| GDDR5 | 4 | 38.146973 | 19.073486 | 0.013961792 |
| HBM2 | 2 | 3.426535 | 1.713268 | 0.000452303 |

Compile and run the diagnostic from the repository root after rebuilding
libpimeval:

```bash
g++ -std=c++17 -O2 -Ilibpimeval/src hipeac/diagnostics/check_copy_model.cpp \
    libpimeval/lib/libpimeval.a -pthread -o /tmp/hipeac-check-copy-model &&
/tmp/hipeac-check-copy-model \
    configs/taco/DDR4_8Gb_x16_3200.ini \
    configs/lpddr/LPDDR4_8Gb_x16_2400.ini \
    configs/gddr/GDDR5_8Gb_x32.ini \
    configs/hbm/HBM2_8Gb_x128.ini
```

Use modeled copy time and modeled PIM-command time as separate performance
metrics. Keep the reported copy energy as a diagnostic and omit it from
physical or end-to-end energy-efficiency comparisons. Report PIM-command
energy separately as a simulator estimate. Choosing a dynamic-energy
correction requires establishing the intended transfer event or power model.
The pilot uses one rank and the existing bandwidth constants.

## First larger size and resource pilot

Run `python3 -B hipeac/scripts/run_size_pilot.py` after the clean both-fixes
build. All 36 cases passed on pilot host and in the local reproduction of the
pinned upstream source with the two fixes.

| Tier | Logical banks and cores | AXPY length | GEMV matrix | GEMM matrices |
| --- | ---: | ---: | --- | --- |
| mid-128 | 128 | 32,768 | 32,768 × 64 | (32,768 × 32) × (32 × 8) |
| large-128 | 128 | 65,536 | 65,536 × 64 | (65,536 × 32) × (32 × 8) |
| mid-64 | 64 | 32,768 | 32,768 × 64 | (32,768 × 32) × (32 × 8) |

All four profiles run all three kernels in each tier. The experiment keeps
one rank, 32 subarrays per bank, 1,024 rows and 8,192 bit columns per subarray,
four simulator threads, and load balancing. Horizontal INT32 regions hold
256 values. At 128 cores, a 32,768-element vector fills one region per core.
Either doubling the vector length or halving the cores crosses into two
regions per core. The 64-bank geometry also halves the modeled capacity.
GEMV and GEMM keep their inner dimensions fixed across the two sizes. The
input helper bounds operands at 1,023 and the longest dot product is 64
terms, so the accumulation is bounded by 66,977,856. AXPY uses a scalar of
at most 49.

The pilot checks the numerical verification logs, simulator configuration,
traffic and command count for each case. The timestamped capture includes
commands, statuses, logs, source diff, hashes, configuration snapshots and
parsed statistics. Host wall time includes benchmark verification and is a
separate measurement from modeled device timings.

### pilot host results

- pilot host capture: `hipeac/results/host-b/20261105T042535409674Z-size-pilot`
- SHA-256 of the pilot host `summary.csv`: `8488910c1344f3059712d6531017e82b7ddccb933f75854012a1e92164e20e58`
- All 36 expected cases were present and passed with launcher status 0.
  The modeled times, energies, payload sizes and command counts matched
  the independent local reproduction at the CSV's printed precision.

For `mid-128` GEMV, the split was:

| Profile | Copy time (µs) | PIM-command time (µs) | Sum (µs) |
| --- | ---: | ---: | ---: |
| DDR4 | 309.944 | 69.136 | 379.080 |
| LPDDR4 | 309.944 | 36.784 | 346.728 |
| GDDR5 | 309.944 | 20.031 | 329.975 |
| HBM2 | 27.841 | 31.580 | 59.421 |

Across the nine workload/tier combinations, GDDR5 had the shortest modeled
PIM-command time and lowest modeled PIM-command energy. HBM2 had the lowest
sum of copy and command times. Its configured rank-bandwidth label is 285,
versus 25.6 for the other profiles. The sum is a model metric with copy
and command time added directly.

Doubling output length at 128 banks and halving bank count at 32,768
outputs both increase modeled regions per core from one to two. Their
PIM-command times matched to the reported precision for all 12
profile/workload pairs and were 1.90–1.98 times the one-region values.
Doubling output length doubled payload bytes and approximately doubled
copy time. At fixed output length, the 64- and 128-bank cases had equal
copy times.

### Fourth size and bank-count combination

Run `python3 -B hipeac/scripts/run_size_pilot.py --tier large-64` for the
12 cases at 65,536 outputs and 64 banks. This tier gives four regions per
core and completes the two-size, two-bank comparison. The existing
large-128 tier provides a copy-time control because it has the same
payload and rank count. For command time, the bank-level formulas for
these commands add one fixed contribution per additional full region.
The four-region time is therefore expected to be approximately
`3 * (two-region time) - 2 * (one-region time)`. The six-decimal-place
runtime prints allow up to 0.003 µs of rounding difference in this check.

The local fourth tier passed 12/12. Its copy times matched the pilot host
large-128 capture at the printed precision. The largest command-time
difference from the prediction was 0.002 µs.

### Completed pilot host matrix

The pilot host fourth-tier summary is from
`hipeac/results/host-b/20261105T044149580207Z-size-pilot`. Its SHA-256 is
`fe4b422f3e132bbbb5157e849ef528faa72eeca661b03138f53df5569d74e60b`.
All 12 rows report passing verdicts and launcher status 0. Their modeled
statistics match the local reproduction. The pilot host summary also confirms
the copy-time control and the four-region command-time prediction, whose
largest residual is 0.002 µs. The pre-commit review checked the 12 raw
logs, exit statuses and input hashes against the recorded results and build.

The two pilot host captures together cover the full initial 48-case matrix.
The [combined CSV](../results/host-b/size-bank-matrix-2026-11-05.csv) records the
source capture on every row. For GEMV, the modeled command times are:

| Memory | 32,768 outputs, 128 banks (µs) | 65,536 outputs, 128 banks (µs) | 32,768 outputs, 64 banks (µs) | 65,536 outputs, 64 banks (µs) |
| --- | ---: | ---: | ---: | ---: |
| DDR4 | 69.136 | 136.740 | 136.740 | 271.948 |
| LPDDR4 | 36.784 | 72.346 | 72.346 | 143.470 |
| GDDR5 | 20.031 | 38.569 | 38.569 | 75.643 |
| HBM2 | 31.580 | 61.688 | 61.688 | 121.904 |

For the 65,536-output cases, halving bank count raises modeled command
time by 1.95–1.99 times across the twelve profile/workload pairs.
Copy time matches at each fixed output length across bank counts. GDDR5
has the shortest command time and lowest modeled command energy across
all twelve workload/tier combinations. HBM2 has the shortest sum of copy
and command times in all twelve. The configured transfer bandwidth,
GDL width, timing parameters and assumed logic energy affect those
rankings. The matrix uses two output lengths, fixed inner dimensions
for GEMV/GEMM and the four selected profiles.

The [November 6 pilot host shape sweep](../results/host-b/20261106T040600853459Z-shape-sweep)
extends this comparison to additional GEMV and GEMM inner dimensions and
GEMM output widths. The [results draft](../report/pilot-results.md#workload-shape-sensitivity)
records the scaling and rankings for those cases.
