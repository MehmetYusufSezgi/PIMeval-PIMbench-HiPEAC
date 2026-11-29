# pilot host parameter audit: supplied console output

The pilot host run was captured on 2 November 2026 at 04:42:29 UTC. The audit used the compiled first-fix library. This directory contains the [parameter CSV](parameters.csv), [clock ratios](clock-scaling.json) and source metadata. The pre-commit review confirmed the CSV against the recorded probe output.

| Profile | Derived GDL (bits) | Rank BW label (GB/s) | tCK multiplier | Row-read multiplier | Combined ACT/PRE multiplier |
| --- | --- | --- | --- | --- | --- |
| DDR4 | 128 | 25.6 | 2 | 2 | 1 |
| LPDDR4 | 256 | 25.6 | 2 | 2 | 1 |
| GDDR5 | 256 | 25.6 | 2 | 2 | 1 |
| HBM2 | 256 | 285 | 2 | 2 | 1 |

The four profiles showed the same clock-sensitivity discrepancy. This run provides the before-correction reference for the [November 5 comparison](../20261105T035501161266Z-parameter-audit/REVIEW.md). The [implementation finding](../../../findings/clock-energy-units-2026-11-02.md) traces the units and describes the correction.
