# Host B captures

This archive contains the profile comparisons, corrected benchmark results, functional controls, energy regressions, and pilot studies from the main research branch. Capture directories retain their dated names and original environment records.

| Ledger | Contents |
| --- | --- |
| [Paper-scale comparison](paper-scale-comparison-2026-11-21.csv) | Matched profile comparisons at ten and sixteen ranks. |
| [Corrected benchmark comparison](corrected-benchmark-comparison-2026-11-22.csv) | AES, k-means, and random forest with their evidence modes. |
| [Functional checks](overnight-functional-checks-2026-11-21.csv) | Prefix sum, chunked vector addition, filter-by-key, and radix sort controls. |
| [GDL width sweep](paper-scale-gdl-sweep-2026-11-21.csv) | Nine bank-level workloads at five widths. |
| [Size/bank pilot](size-bank-matrix-2026-11-05.csv) | Earlier workload-size and bank-count comparisons. |
| [Smoke comparison](smoke-comparison-2026-10-30.csv) | Initial four-profile checks. |

Source and log paths in these ledgers are relative to this directory unless explicitly rooted at `hipeac/results/host-b/`. The [current summary builders](../../scripts/) and [reproduction commands](../../REPRODUCE.md) use this archive. Replay into fresh output directories to preserve the recorded runs.

The archive was moved from `hipeac/results/` into `hipeac/results/host-b/` after merge commit `afd57eaea982030440e029caa3182033d8f96a74`. Raw logs, captured command files, timing output, configuration snapshots, and capture-time metadata retain their original bytes. Historical paths inside those records describe the layout at capture time. Replay helpers and path-bearing CSVs were adapted to the new layout; their numerical measurements were preserved.

The [publication edits manifest](publication-edits.tsv) records the pre-edit and current public SHA-256 hashes for adapted files. Existing entries retain their earlier pre-cleanup hashes; newly adapted files use the merged snapshot above as their pre-edit version. Capture-time hash inventories still describe the recorded versions. That merged snapshot preserves the complete layout and bytes before this move.

See the [Host A archive](../host-a/) for the other collaborator's captures and the [manuscript evidence audit](../../MANUSCRIPT-EVIDENCE.md) for the matched selection and limitations.
