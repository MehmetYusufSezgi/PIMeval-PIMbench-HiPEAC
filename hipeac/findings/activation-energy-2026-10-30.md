# LPDDR/GDDR activation-energy inconsistency — 30 October 2026

## Evidence

The original bank-level GDDR5 smoke runs produced PIM-command energies of -0.000603 mJ (AXPY), -0.019613 mJ (GEMV) and -0.142302 mJ (GEMM), despite correct numerical outputs. Raw logs remain under ../results/20261030T043406Z-ekin-memory-smoke/.

At source revision 9d0ab1da1150b6f431812fa4458bfe30253d75df:

- libpimeval/src/pimParamsGDDRDram.h and pimParamsLPDDRDram.h, getPjActivate(), use VDD * (IDD0 * tRP - IDD3N * tRAS).
- Their own getPjActPre() uses VDD * (IDD0 * (tRAS + tRP) - IDD3N * tRAS - IDD2N * tRP).
- getPjPrecharge() uses VDD * (IDD0 - IDD2N) * tRP.
- DDR/HBM activation getters use VDD * (IDD0 - IDD3N) * tRAS.
- pimPerfEnergyBase.cpp imports the split activation/precharge terms, and pimPerfEnergyBankLevel.cpp uses their sum in arithmetic, broadcast and other command energy.

The LPDDR/GDDR split getters therefore disagree with the combined getter by VDD * IDD0 * (tRP - tRAS). This is a concrete algebraic inconsistency independent of a physical calibration claim.

## Supplied-profile diagnostic

Values below are in the getters' existing model convention; the pJ naming and clock-cycle/ns conversion require a separate dimensional audit.

| Profile | Original activation | Precharge | Original sum | Combined getter | Corrected activation |
| --- | --- | --- | --- | --- | --- |
| DDR4 | 2433.6 | 1531.2 | 3964.8 | 3964.8 | unchanged |
| LPDDR4 | -364.8 | 828 | 463.2 | 2095.2 | 1267.2 |
| GDDR5 | -2568 | 396 | -2172 | 1236 | 840 |
| HBM2 | about 396 | about 420 | about 816 | about 816 | unchanged |

A standalone C++ diagnostic using the real parameter factory/getters was compiled against 13 freshly fetched parameter/utility source files from the recorded revision. All fetched byte contents matched their returned Git blob SHA. On the assistant environment, the original diagnostic returned 1, failing nonnegative/consistency checks for LPDDR4 and GDDR5. A private source copy with the two activation terms corrected returned 0 for all four profiles. DDR/HBM values and timing/bandwidth getters were unchanged. See the before/after diagnostic CSVs in the run directory.

## Narrow correction

Replace IDD0 * tRP with IDD0 * tRAS in those two activation getters, matching DDR/HBM and restoring activation + precharge = combined. The separate correction patch adds hipeac/diagnostics/check_activation_energy.cpp.

This is not a new PIM architecture, pipeline or bandwidth model. It repairs the parameter algebra required by the existing LPDDR/GDDR study. It does not finish the power-parameter provenance audit or prove physical accuracy; do not clamp negative output or silently overwrite the old results.

## Validation status

Update, 2 November 2026: the supplied Ekin PC terminal output confirms application of the correction, a clean library rebuild, rebuilding all three workloads, and a passing four-profile parameter diagnostic. Direct logs were saved under ../results/20261102T035818Z-ekin-energy-check/. LPDDR4/GDDR5 activation values now read 1267.2/840, and both nonnegative and consistency flags are 1 for all profiles. End-to-end corrected workload runs and the dimensional/provenance audit remain pending. The automated runner is ../scripts/run_energy_regression.py.

Subsequent update, 2 November 2026: the Ekin PC workload regression reports 12/12 passed under ../results/20261102T040725003575Z-energy-regression/. DDR4/HBM2 command energies were unchanged; all three LPDDR4 energies increased and all three GDDR5 energies became positive. Traffic, command counts, modeled times and copy energy matched at printed precision, and the original-verifier output checks passed. See [the workload comparison](activation-energy-regression-2026-11-02.md). This update is based on the supplied runner console output; raw files remain on the PC.

Remaining: commit the correction with its recorded evidence; complete timing-unit, current-measurement condition and physical profile/provenance checks before energy-efficiency claims. Wider inputs and architectures are not covered by this 12-case regression.
