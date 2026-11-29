# Remaining-application pilot — 18 November 2026

This capture completed 64 cases: 48 verification passes and 16 failures. Failures are retained in summary.csv, validation.json and the raw logs. Exit status 1 from the runner indicates these failures, not an interrupted experiment; completion.json records completion.

[Study findings and coverage](../../../findings/remaining-benchmarks-2026-11-18.md) explain verification limits and pending work. All four launcher architectures and all four memory profiles were exercised. Environment, revision, tracked-source diff, source/library/binary hashes, exact runner/helper/harness copies, profiles, generated inputs, build commands/statuses, per-case commands/logs/statuses, CSV and JSON are archived. Review.json was independently checked against raw output by validate_remaining_pilot.py. Fixture hashes and cross-profile traffic/command counts were checked as well.

The first capture built every remaining PIMbench application and ran image, graph, AES, k-means, random-forest and general functional checks. The follow-up instrumented AES's CPU/PIM comparison and ran bounded filter kernels. Read the archived case-plan.json and scripts for this capture's exact plan; the live runner has since gained the follow-up checks.

A stock source file is included unchanged by the AES/k-means/random-forest harness, with its main renamed. Only the harness entry point supplies fixtures and checks results. Filter's instrumented source uses srand(1), checks every PIM bitmap entry and exits before host postprocessing and its 4 GiB cache-flush vector; its PIM API sequence is unchanged. That is a kernel test, not a complete filter application benchmark. The original application and model sources were not edited.

The general functional suite uses random_device; its actual random vectors/seed were not saved. It checks functional results but prints unsupported performance-model warnings; do not use its timing/energy totals for comparisons. Model screening elsewhere establishes completed finite statistics and absence of warnings, not hardware accuracy. Common geometry does not equalize architectural resources. Copy energy remains diagnostic; its deferred concern was not investigated.

Execution used a 45-second per-case timeout, disabled core dumps and a 3 GiB address-space limit. No execution timed out or hit the limit. Simulator wall time includes host work and verification and is separate from analytical modeled time.

Revalidate from the repository root:

```bash
python3 hipeac/scripts/validate_remaining_pilot.py hipeac/results/host-b/20261118T062113517918Z-followup-remaining-pilot
```
