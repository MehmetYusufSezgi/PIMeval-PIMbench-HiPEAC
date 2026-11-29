# Is negative activation energy an intentional intermediate? — 17 November 2026

## Conclusion and qualification

A negative baseline-relative component can be legitimate in an energy-accounting
scheme. Negativity alone is not proof of a bug. Here, however, the LPDDR/GDDR
split and combined formulas disagree, there is no compensating term in the
inspected consumers or reporting path, and an untouched upstream GDDR5 command
reports negative final command energy including its background term. The evidence
supports an internal accounting error rather than an intentional signed offset.
Author confirmation of intent and physical calibration remain separate questions.

## Exhaustive symbol trace in the simulator

Searched the simulator for getPjActivate, getPjPrecharge, getPjActPre, m_eACT,
m_ePRE and m_eAP, including declarations, assignments, consumers and statistics.
The parameter factory selects a concrete memory-protocol class. The base model
imports each getter with only a positive pJ-to-mJ conversion. No sign reversal,
clamping, offset rebasing or mutation of m_eACT/m_ePRE was found after construction.

Direct split-term consumers occur in bank-level arithmetic, logical operations,
reduction, broadcast and prefix sum; in Aquabolt arithmetic; and in AiM MAC.
This identifies affected code paths, not evidence that arbitrary memory/architecture
combinations are physically meaningful. Bit-serial and Fulcrum use the combined
m_eAP term, not the erroneous split terms, in the inspected source. Consequently,
the first correction does not affect those paths. The second correction is outside
this experiment.

For broadcast, pimCmdBroadcast::updateStats passes the returned perfEnergy directly
to recordCmd. recordCmd adds m_mjEnergy; showCmdStats sums and prints it as
Energy(mJ). No later positive background reconciliation was found. The broadcast
model already adds background power times command duration before returning.

Fetched upstream main versions of pimPerfEnergyBase.cpp, pimPerfEnergyBankLevel.cpp,
pimPerfEnergyAquabolt.cpp, pimPerfEnergyAim.cpp and pimStats.cpp through the GitHub
connector. Their returned Git blob hashes all match pinned revision
19ae831ccb522af8e66cad73677655d6e676d764. The earlier upstream check confirmed
the original parameter headers remain unchanged as well.

## Accounting test independent of negativity

Original LPDDR/GDDR formulas (clock conversion deliberately left unchanged):

    A = V * (I0 * RP - I3 * RAS)
    P = V * (I0 - I2) * RP
    C = V * (I0 * (RAS + RP) - I3 * RAS - I2 * RP)

Thus A + P - C = V * I0 * (RP - RAS).
A different signed decomposition could be valid if its counterpart compensated
for this difference. The existing precharge getter does not. DDR/HBM use RAS in
the activation I0 term and satisfy A + P = C. Changing only that term in LPDDR/GDDR
restores the same identity; merely clamping negative activation would not.

The quantities are already background-subtracted, not raw total chip energies.
Micron TN-41-01, page 6, equation 10, describes subtracting active standby over
RAS and precharged standby over the rest of RC. Its combined ACT/PRE accounting
supports the background subtraction in C. This is supporting context for the
combined formula, not independent calibration of PIMeval's split or its LPDDR/GDDR
physical parameters.

Reference: https://kolegite.com/EE_library/application_notes/memories/TN41_01DDR3_Power.pdf

## Fresh isolated original-source experiment

Evidence: [capture](../results/host-b/20261117-activation-sign-audit/README.md).
Exported the pinned upstream source into an isolated directory, built its original
library and linked a minimal broadcast program. All 1024 INT32 outputs were checked
against the broadcast value 7. Ran four launcher targets and four profiles, then
rebuilt the affected parameter classes and factory with only the two RP-to-RAS
changes. No tCK correction or other model change was included.

All 32 cases numerically verified. All 16 paired timing and energy-delta checks
passed at printed precision. Final bank-level command energies in mJ:

| Profile | Original | First correction only |
| --- | ---: | ---: |
| DDR4 | 0.000536 | 0.000536 |
| LPDDR4 | 0.000074 | 0.000283 |
| GDDR5 | -0.000255 | 0.000181 |
| HBM2 | 0.000132 | 0.000132 |

GDDR5 is negative even after write and background contributions. LPDDR4's positive
total masks an undercount, showing why output sign alone is an insufficient test.
BitSIMD-V, BitSIMD-V-AP and Fulcrum command energies were unchanged by this isolated
correction for all four profiles. Bank-level changes match exactly the expected
128 * V * I0 * (RAS - RP) / 1e9 within printed rounding (0.000208896 mJ for
LPDDR4 and 0.000436224 mJ for GDDR5).

The working simulator library and existing captures were not modified. The
experiment tests internal arithmetic and propagation, not physical hardware energy
or the authors' unpublished intent. The deferred transfer-energy concern was not
investigated.

## DDR/HBM follow-up

Re-inspected both original headers and ran the compiled parameter diagnostic for
the supplied DDR4 and HBM2 profiles. The isolated library used here includes only
the LPDDR/GDDR first correction: DDR/HBM source and formulas are unchanged from
upstream, and the clock-period correction is absent. Saved commands and output in
`ddr-hbm-commands.json` and `ddr-hbm-getters.csv` in the capture.

| Profile | Original activation | Original precharge | Sum | Combined |
| --- | ---: | ---: | ---: | ---: |
| DDR4 | 2433.6 | 1531.2 | 3964.8 | 3964.8 |
| HBM2 | 396.000030518 | 420.000030518 | 816.000061035 | 816.000061035 |

Both pass nonnegativity and split-versus-combined consistency for the supplied
profiles. The small HBM deviations from 396/420/816 reflect floating-point storage.
These are original getter outputs, not clock-corrected pJ values. Their split
algebra is consistent for arbitrary parameters: V*(I0-I3)*RAS plus
V*(I0-I2)*RP equals the existing combined expression. This establishes absence
of the first issue, not calibration of the physical activation/precharge split.
The separate missing tCK factor still applies: DDR4 needs 0.63 for these terms;
the HBM2 profile's tCK of 1 masks the omission numerically. Existing broadcast
comparisons also confirm DDR/HBM outputs do not change under the LPDDR/GDDR-only
first correction.
