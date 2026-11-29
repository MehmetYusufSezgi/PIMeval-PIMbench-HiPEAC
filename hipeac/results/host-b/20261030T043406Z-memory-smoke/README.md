# Initial LPDDR4/GDDR5/HBM2 smoke results

Source revision: 9d0ab1da1150b6f431812fa4458bfe30253d75df. Host: pilot host. Run directory timestamp: 20261030T043406Z (UTC).

The 23 original files were supplied in hipeac-memory-smoke.tar.gz: nine tee log captures, nine exit-status files, three memory-profile snapshots, commit.txt and working-tree.txt. `SHA256SUMS` records the supplied archive hashes. The checked-in working-tree record identifies the new capture directory as untracked. Its path was normalized for publication and its hashes are listed in [the publication edits manifest](../publication-edits.tsv).

All nine small functional checks completed with zero recorded pipeline status, expected copied bytes/command counts, matching configuration and no reported numerical mismatch. GEMV explicitly printed Correct Answer!!; GEMM reached verification. Read validation.json for the separate checks.

## Energy blocker

All three GDDR5 runs report negative PIM-command energy. LPDDR4 also has an inconsistent activation-energy getter despite its positive aggregate output. summary.csv preserves those raw values and flags the affected rows. Do not use them for energy-efficiency claims.

The separate correction and parameter regression diagnostic are described in ../../../findings/activation-energy-2026-10-30.md. That diagnostic was compiled and run in a separate validation environment against the recorded source revision. diagnostic-before.csv and diagnostic-after.csv record its observations with only profile path labels normalized. The after file describes a candidate correction; it is not a new workload run.

## Interpretation

- summary.csv: nine uploaded runs; runtimes in milliseconds, energy in millijoules.
- ../smoke-comparison-2026-10-30.csv: combines these with the three archived DDR4 cases.
- copy_plus_pim_runtime_ms sums printed copy/command times; host layout work, unreported invocation overhead and simulator wall time are excluded.
- Timing and bandwidth getters were unchanged in the candidate parameter correction test.
- Numerical smoke checks and internal energy consistency do not establish absolute hardware performance/energy accuracy.
