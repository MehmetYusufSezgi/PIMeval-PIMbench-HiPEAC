# Corrected activation-energy parameter check — Ekin PC

Run timestamp: 20261102T035818Z (UTC), 2 November 2026. This note summarizes terminal output supplied by the user; the original directly captured logs are on the PC in this same directory. Their raw files have not been independently downloaded for review.

The two header changes replaced IDD0 * tRP with IDD0 * tRAS in the LPDDR/GDDR activation getters. The user clean rebuilt the library, rebuilt the three selected benchmarks, compiled the C++ diagnostic and ran it against the four original profiles. The final success message was reached with set -euo pipefail, and every row reported nonnegative=1 and consistent=1.

| Profile | Activation | Precharge | Sum | Combined | Nonnegative | Consistent |
| --- | --- | --- | --- | --- | --- | --- |
| DDR4 | 2433.6 | 1531.2 | 3964.8 | 3964.8 | 1 | 1 |
| LPDDR4 | 1267.2 | 828 | 2095.2 | 2095.2 | 1 | 1 |
| GDDR5 | 840 | 396 | 1236 | 1236 | 1 | 1 |
| HBM2 | 396.000030518 | 420.000030518 | 816.000061035 | 816.000061035 | 1 | 1 |

Values use the getters' existing model convention; this does not resolve the separate pJ/time-unit audit. Bandwidth and row-read/tCCD values matched the earlier diagnostic. The diagnostic does not execute AXPY/GEMV/GEMM: the new workload regression remains pending.

The terminal commands saved parent-commit.txt, working-tree.txt, source-changes.patch, build/clean logs and exit statuses, and energy-check.log with its exit status. The parent commit value was not included in the supplied transcript; read the file for the exact revision. The correction was uncommitted during the check, so the diff is part of its provenance. Preserve these files when committing this note.
