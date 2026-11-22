# Upstream energy-formula check — 17 November 2026

Read the current default branch (`main`) of UVA-LavaLab/PIMeval-PIMbench through
the GitHub connector. All four parameter headers retain the original formulas:

- LPDDR and GDDR `getPjActivate()` still use `IDD0 * tRP` rather than `IDD0 * tRAS`.
- DDR, LPDDR, GDDR and HBM `getPjActivate()`, `getPjPrecharge()` and
  `getPjActPre()` still omit the clock-period multiplier `tCK`.

The fetched header blob hashes match the original pinned baseline's blobs:

| Header | Fetched Git blob SHA |
| --- | --- |
| pimParamsDDRDram.h | 02df462c6d256f3403201bf7577d73499ebb17c3 |
| pimParamsLPDDRDram.h | abdde1d576322dfbf68a9b508dcab281a0bd1902 |
| pimParamsGDDRDram.h | 41fbdc0a4eb95fed9047dba7a68ca66a96e3a136 |
| pimParamsHBMDram.h | 45ebcd47a8ab6be4d36ea42bc759c009083f33e8 |

Source directory: https://github.com/UVA-LavaLab/PIMeval-PIMbench/tree/main/libpimeval/src

Both local corrections remain absent from the inspected upstream default-branch
headers. This is a source inspection, not a fresh upstream workload execution.
Other branches, open issues and pull requests were not assessed. No upstream
files or local simulator sources were modified. The deferred third concern was
outside this check.
