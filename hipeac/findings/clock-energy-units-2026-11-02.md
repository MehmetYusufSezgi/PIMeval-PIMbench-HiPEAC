# Activation/precharge clock conversion — 2 November 2026

## Observed on the pilot host

The [November 2 audit](../results/host-b/20261102T044229042932Z-parameter-audit) captures four profiles. Doubling only tCK doubled the row-read getter and left the combined activation/precharge getter unchanged for every profile. The pre-commit review confirmed the parameter CSV against the recorded probe output.

## Unit derivation and downstream use

The constructors load tRAS/tRP as cycle counts and tCK as ns per cycle. With VDD in volts and IDD in mA, VDD * IDD is mW. Therefore:

    energy (pJ) = voltage (V) * current (mA) * duration (ns)
    duration (ns) = cycle_count * tCK (ns/cycle)

Before this correction, the activation, precharge and combined getters omitted tCK. Their values retained V*mA*cycle units, while pimPerfEnergyBase.cpp divided them by 10^9 as if they were pJ. The bank-level command-energy equations use those converted terms directly. The read, write and logic getters already included tCK.

This is separate from the preceding LPDDR/GDDR correction: that correction selected the appropriate cycle count, tRAS. This correction converts the cycle-valued duration to actual time. Apply tCK once to each of getPjActivate(), getPjPrecharge() and getPjActPre() in DDR, LPDDR, GDDR and HBM. Multiplying all three preserves activation + precharge = combined. Their outputs retain the existing public interface.

## Corrected behavior

Expected original-profile combined getter values after the clock conversion:

| Profile | Previous combined getter | tCK (ns) | Converted combined getter |
| --- | --- | --- | --- |
| DDR4 | 3964.8 | 0.63 | 2497.824 |
| LPDDR4 | 2095.2 | 0.83 | 1739.016 |
| GDDR5 | 1236 | 0.667 | 824.412 |
| HBM2 | 816.000061035 | 1 | 816.000061035 |

The new values have the intended pJ dimensions under the model's current/voltage conventions; physical calibration and current provenance remain separate. These are parameter components, not complete workload energies. Default HBM values are unchanged because tCK=1; its implementation still needs the clock conversion for other clock periods. Lower DDR/LPDDR/GDDR numbers represent unit normalization, not a hardware energy-efficiency improvement.

The correction adds the clock-period factor to 12 return expressions in four parameter headers.

## Parameter validation

An off-host check tested the compiled parameter getters with the earlier activation fixes and the clock-period correction. The comparison rejected the stale library and accepted all eight rows after a clean rebuild. It checked the expected tCK factors, nonnegative phase energies, the activation-plus-precharge sum and the timing, bandwidth and profile controls.

On 5 November 2026, the pilot host cleanly rebuilt the library and all three benchmarks. The audit reported row-read and combined activation/precharge ratios of 2 for all four profiles when tCK doubled, followed by `Clock-unit comparison: PASS (8 parameter rows)`. The [pilot host run review](../results/host-b/20261105T035501161266Z-parameter-audit/REVIEW.md) links the reported evidence and the pre-correction audit.

The optional --compare-to mode in audit_memory_parameters.py compares against an audit captured before this clock correction. It records per-row checks in clock-unit-validation.json and returns nonzero on failure. Without that option, the original observation-only audit behavior remains available.

```bash
bash hipeac/scripts/check_clock_energy_fix.sh \
    hipeac/results/host-b/20261102T044229042932Z-parameter-audit
```

The workflow clean rebuilds the library and all three benchmarks with logs, runs a new audit and compares it with the original pilot host audit. Expected: four rows with row-read x2 and combined ACT/PRE x2, followed by Clock-unit comparison: PASS (8 parameter rows). The production profile bytes are not changed; temporary clock variants remain in a new results directory.

## Model stages and remaining work

1. Original upstream: LPDDR/GDDR activation-term inconsistency and negative GDDR workload energy.
2. First correction: correct tRAS selection; 12/12 workload regression passed, but activation/precharge units still omitted tCK.
3. The clock-period correction applies tCK to the three activation/precharge getters in all four classes. The pilot host parameter comparison passed all eight rows, and the [workload regression](../results/host-b/20261105T041851710339Z-clock-energy-regression) passed all 12 cases on 5 November 2026.

Use `python3 -B hipeac/scripts/run_energy_regression.py --clock-fix` for the build with both corrections. It compares the command energy with the recorded first-fix results and checks the predicted change from the clock-period factor. The earlier captures retain the results for their own source revisions.

The host-copy dynamic-energy units and the provenance of the current, profile and ALU parameters remain open. The evidence establishes the missing conversion in the audited implementation. Assessing its effect on published figures requires identifying the revision used to generate those figures and rerunning the relevant experiments.
