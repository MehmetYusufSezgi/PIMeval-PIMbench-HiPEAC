# Corrected activation-energy parameter check — pilot host

The pilot host run was captured on 2 November 2026 at 03:58:18 UTC. This directory contains the build and diagnostic logs and their exit statuses.

The two header changes replaced IDD0 * tRP with IDD0 * tRAS in the LPDDR/GDDR activation getters. The check used a clean library build and rebuilt the three selected benchmarks, compiled the C++ diagnostic and ran it against the four original profiles. The final success message was reached with set -euo pipefail, and every row reported nonnegative=1 and consistent=1.

| Profile | Activation | Precharge | Sum | Combined | Nonnegative | Consistent |
| --- | --- | --- | --- | --- | --- | --- |
| DDR4 | 2433.6 | 1531.2 | 3964.8 | 3964.8 | 1 | 1 |
| LPDDR4 | 1267.2 | 828 | 2095.2 | 2095.2 | 1 | 1 |
| GDDR5 | 840 | 396 | 1236 | 1236 | 1 | 1 |
| HBM2 | 396.000030518 | 420.000030518 | 816.000061035 | 816.000061035 | 1 | 1 |

Values use the first-fix getter convention. Bandwidth and row-read/tCCD values matched the earlier diagnostic. The subsequent [first-fix workload regression](../20261102T040725003575Z-energy-regression) passed 12/12, and the [clock-period audit](../20261105T035501161266Z-parameter-audit/REVIEW.md) validated the separate timing-unit correction.

The [parent revision](parent-commit.txt), [working-tree record](working-tree.txt) and [source patch](source-changes.patch) identify the source used for this check.
