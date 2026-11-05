# Ekin parameter audit: supplied console output

Run: 20261102T044229042932Z (UTC), 2 November 2026. The user ran the audit against the current compiled library after applying the diagnostic/documentation patch. This note summarizes their console output; raw parameters.csv, clock-scaling.json, source metadata and other captures remain in this directory on the PC and have not been independently downloaded.

| Profile | Derived GDL (bits) | Rank BW label (GB/s) | tCK multiplier | Row-read multiplier | Combined ACT/PRE multiplier |
| --- | --- | --- | --- | --- | --- |
| DDR4 | 128 | 25.6 | 2 | 2 | 1 |
| LPDDR4 | 256 | 25.6 | 2 | 2 | 1 |
| GDDR5 | 256 | 25.6 | 2 | 2 | 1 |
| HBM2 | 256 | 285 | 2 | 2 | 1 |

The collector completed. This is successful evidence collection, not a passed energy-calibration test. The same clock-sensitivity discrepancy is present in all four profiles. See ../../findings/clock-energy-units-2026-11-02.md for the dimensional trace and separate candidate correction. Preserve these original files as the before-correction reference.
