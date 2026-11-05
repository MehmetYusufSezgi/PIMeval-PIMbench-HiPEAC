# Memory-parameter audit — 2 November 2026

## Scope and status

The user confirmed pushing the correction and earlier validation records. The new private commit SHA was not supplied; the collector below records the actual checkout's revision and source diff. The assistant cannot currently inspect the private remote through its GitHub connection.

This source audit uses upstream revision 19ae831ccb522af8e66cad73677655d6e676d764 plus the two already-validated LPDDR/GDDR activation corrections. Relevant base/bank-level/device/configuration files were fetched at that exact revision. Parameter-source blobs already fetched from the documentation-only descendant 9d0ab1d were retained; they are unchanged by that documentation commit. Saved source bytes were checked against the returned Git blob hashes before inspection.

The four INIs are the original profiles used by the 12-case study. The assistant's initial parameter probe used the parameter factory, constructors and utilities with the two activation multipliers corrected. The Ekin observations are recorded below.

## Selected model parameters

| Profile | Device width (bits) | Burst length | Derived GDL/SIMD width (bits) | Model chips/rank factor | Default rank BW label (GB/s) |
| --- | --- | --- | --- | --- | --- |
| DDR4 | 16 | 8 | 128 | 4 | 25.6 |
| LPDDR4 | 16 | 16 | 256 | 4 | 25.6 |
| GDDR5 | 32 | 8 | 256 | 4 | 25.6 |
| HBM2 | 64 | 4 | 256 | 2 | 285 |

GDL width is computed as device_width * BL in pimPerfEnergyBase.cpp; bank-level SIMD width follows it in pimPerfEnergyBankLevel.h. It is a model derivation, not an independently verified wire count. In these selected files, GDDR5 is 256 bits wide, rather than the 512-bit GDDR example mentioned in paper section 10. The selected HBM filename contains x128 but its contents use device_width=64. Actual fields determine the results.

| Profile | tCK (ns) | tRAS (cycles) | tRP (cycles) | Row-read getter (ns) | tCCD_L getter (ns) |
| --- | --- | --- | --- | --- | --- |
| DDR4 | 0.63 | 52 | 22 | 46.62 | 5.04 |
| LPDDR4 | 0.83 | 32 | 15 | 39.01 | 4.98 |
| GDDR5 | 0.667 | 56 | 24 | 53.36 | 2.001 |
| HBM2 | 1 | 33 | 14 | 47 | 4 |

The row-read getter is tCK * (tRAS + tRP). Constructors load these timings directly; separate getters convert cycle-valued timings to ns. The bandwidth defaults are class members rather than values derived from those INI timings. Equal DDR/LPDDR/GDDR copy times are therefore expected under the current one-rank setup.

## Geometry and bandwidth interpretation

The study supplies geometry separately: one rank, 128 banks/rank, 32 subarrays/bank, 1024 rows/subarray, 8192 bit columns/subarray. Bank-level aggregation produces 128 cores, each with 32768 logical rows and 8192 bit columns. Their implied bit-cell capacity is 4 GiB. This is logical simulated capacity, not host RAM allocated by a functional run, and is not the paper's 128-GB full-evaluation configuration.

The INIs specify 8/8/16/16 banks per chip for DDR4/LPDDR4/GDDR5/HBM2, respectively; those fields do not replace the explicit functional simulator geometry. Their channel counts are 1/1/1/8. Do not treat those INI fields as proof that the current synthetic geometry is a native product configuration. In this copy path, bandwidth scales with simulator numRanks, not directly with INI channels. Paper section 5.3 treats these modeled ranks as independent channels; section 10 describes 285 GB/s for a complete HBM stack. The mapping must be stated before system-level comparisons.

The transfer equation is bytes / (rankBW * numRanks * 1024^3 / 1000), yielding milliseconds. The printed GB/s label therefore uses a binary conversion. A decimal GB/s interpretation would use 10^9. Retain the current convention for reproduction and explicitly label it; do not silently mix the two or multiply the 285 default by the HBM INI's eight channels again.

## Energy-unit questions requiring resolution

1. The corrected activate, precharge and combined getters still use VDD * current * cycle-valued timings, without tCK. The base model divides their output by 10^9 as if it were pJ. In contrast, the read/write/logic getters include tCK. With current and cycle parameters held fixed, conversion from V*mA*cycles to V*mA*ns requires tCK. This is a dimensional concern affecting all four parameter classes; positive output alone does not settle it.
2. The host-copy path multiplies m_eW or m_eR, already stored as mJ, by msRuntime, then adds a W * ms background term. Under the declared units, the first term has units mJ*ms rather than mJ. Resolving the intended event count versus power interpretation requires a separate model decision. No correction is included in this audit.
3. Current values and the bank-level arithmetic-energy constants require provenance/operating-condition review. The paper describes Micron-based DRAM energy and Fulcrum-derived ALU energy; the profile filenames alone do not identify manufacturer part numbers or establish a common current measurement condition across technologies.

The first issue was exercised with temporary INI copies where only tCK was doubled. On the assistant's real compiled parameter implementation, every profile showed row-read/read-energy/write-energy ratios of 2, but activation, precharge and combined getter ratios of 1. See assistant-clock-scaling.json. This is a controlled unit-sensitivity experiment, not a proposal that real-device current remains constant when its clock changes. It does not invalidate the earlier algebraic correction; it demonstrates why energy calibration remained a separate audit item.

## Collect the current private checkout

After the already-completed clean rebuild:

```bash
python3 hipeac/scripts/audit_memory_parameters.py
```

The standard-library collector compiles a read-only C++ probe against the existing libpimeval.a and creates a fresh timestamped results directory. It saves the real revision, working status, source diff against the pinned baseline, source/library/config hashes, INI fields, exact commands, compiler/probe logs and exit statuses, parameters.csv and clock-scaling.json. Only temporary copies inside the results directory receive the changed tCK. It does not change production INIs, model source or existing evidence, and performs no workload runs.

Exit zero means collection completed. The ratios describe the modeled parameters. The assistant validated the collector against the pinned parameter implementation with the two initial corrections, including a comparison of the production profile bytes.

## Consequences for the main study

The Ekin [November 2 audit](../results/20261102T044229042932Z-parameter-audit) reproduced row-read ×2 and combined ACT/PRE ×1 for all four profiles when tCK doubled. After applying the [clock-period correction](clock-energy-units-2026-11-02.md), the Ekin [November 5 audit review](../results/20261105T035501161266Z-parameter-audit/REVIEW.md) records combined ACT/PRE ×2 for every profile and a pass across all eight parameter rows. Workload validation for the corrected model remains pending.

- Keep performance/copy/energy results separate and describe the current geometry as a controlled model comparison.
- Use the actual 128/256/256/256-bit widths and documented bandwidth convention when interpreting results.
- Finish current-checkout collection, energy dimensions and profile provenance before making absolute energy-efficiency rankings. Do not extend the original negative-energy figures into rankings.
- Define the main input-size matrix after the parameter table is verified. Keep bounded inputs and check INT32 accumulation overflow when enlarging GEMV/GEMM dimensions.
- Preserve the tested correction, current baseline behavior and any later energy-model revision as separate recorded stages.

## Primary sources

- [Pinned parameter classes](https://github.com/UVA-LavaLab/PIMeval-PIMbench/tree/19ae831ccb522af8e66cad73677655d6e676d764/libpimeval/src): pimParamsDDRDram, pimParamsLPDDRDram, pimParamsGDDRDram, pimParamsHBMDram headers and constructors.
- [Pinned base model](https://github.com/UVA-LavaLab/PIMeval-PIMbench/blob/19ae831ccb522af8e66cad73677655d6e676d764/libpimeval/src/pimPerfEnergyBase.cpp) and [bank-level model header](https://github.com/UVA-LavaLab/PIMeval-PIMbench/blob/19ae831ccb522af8e66cad73677655d6e676d764/libpimeval/src/pimPerfEnergyBankLevel.h).
- Supplied paper: sections 5.3, 5.4 and 10. Its equation (1) gives the combined activation/precharge expression, and its detailed DRAM comparison omits LPDDR/GDDR.
- [DRAMsim3 configuration code](https://github.com/umd-memsys/DRAMsim3/blob/29817593b3389f1337235d63cac515024ab8fd6e/src/configuration.cc): primary reference for compatible INI conventions. It explicitly describes intermediate V*mA*cycle quantities; compatibility is not independent validation of PIMeval energy units.
- [DRAMsim3 LPDDR4 profile](https://github.com/umd-memsys/DRAMsim3/blob/29817593b3389f1337235d63cac515024ab8fd6e/configs/LPDDR4_8Gb_x16_2400.ini) matches the selected LPDDR timing/current fields. The [same-named HBM profile](https://github.com/umd-memsys/DRAMsim3/blob/29817593b3389f1337235d63cac515024ab8fd6e/configs/HBM2_8Gb_x128.ini) differs from the PIMeval profile in device width, tRAS and tCCD values; it must not be substituted silently.
- [Micron DRAM power calculators](https://www.micron.com/sales-support/design-tools/dram-power-calculator) lists TN-40-07, the DDR4 power note cited by the paper, as well as technology-specific calculators. Manufacturer-profile validation is not completed by locating that reference.
