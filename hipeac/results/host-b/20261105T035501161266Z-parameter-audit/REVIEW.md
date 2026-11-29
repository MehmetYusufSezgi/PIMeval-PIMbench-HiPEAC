# pilot host clock-period validation — 5 November 2026

Recorded from the pilot host terminal output. The clean rebuild regenerated `libpimeval.a` and relinked AXPY, GEMV and GEMM. The [rebuild log](../20261105T035451702049068Z-clock-unit-rebuild/clock-audit.log) contains the audit console output.

| Memory profile | Clock period multiplier | Row-read time multiplier | Combined activation/precharge energy multiplier |
| --- | ---: | ---: | ---: |
| DDR4 | 2 | 2 | 2 |
| LPDDR4 | 2 | 2 | 2 |
| GDDR5 | 2 | 2 | 2 |
| HBM2 | 2 | 2 | 2 |

The comparison against the [November 2 audit](../20261102T044229042932Z-parameter-audit) reported `PASS` for eight parameter rows. For each profile, the checker uses the original clock period and a doubled period to verify the tCK conversion for activation, precharge and their combined energy. It also checks the sum identity, nonnegativity, and the timing, bandwidth and profile controls. [Validation JSON](clock-unit-validation.json) · [Clock ratios](clock-scaling.json) · [Rebuild logs](../20261105T035451702049068Z-clock-unit-rebuild)

The run captures the parent revision in `commit.txt`, the working tree status and the source diff against the pinned baseline. The [implementation finding](../../../findings/clock-energy-units-2026-11-02.md) explains the missing conversion. The subsequent [workload regression](../20261105T041851710339Z-clock-energy-regression) passed all 12 cases with both fixes.
