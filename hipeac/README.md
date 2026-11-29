# HiPEAC research artifacts

This study reproduces aspects of the published PIMeval/PIMbench characterization and extends it to a matched DDR4, LPDDR4, GDDR5, and HBM2 comparison. The manuscript covers 15 workloads on bit-serial, Fulcrum, and bank-level PIM and studies bank-level global data-line width. Two energy accounting fixes were merged upstream in [PR 324](https://github.com/UVA-LavaLab/PIMeval-PIMbench/pull/324). Isolated research drivers exercise the AES, k-means, and random-forest benchmark corrections proposed in [PR 325](https://github.com/UVA-LavaLab/PIMeval-PIMbench/pull/325).

## Reproduce

Use Linux with Bash, GNU Make, a C++17 compiler, Python 3.8 or later, and ripgrep. The recorded paper-scale commands also use GNU coreutils and GNU time. AES reference checks use OpenSSL. The [reproduction guide](REPRODUCE.md) gives build commands, the pinned source export for Host B, and instructions for replaying captures into new output directories. Some full-size functional runs require tens of GiB of host RAM.

## Results and logs

| Record | Contents |
| --- | --- |
| [Paper-scale comparison](results/host-b/paper-scale-comparison-2026-11-21.csv) | Host B profile comparisons with geometry, evidence basis, traffic, model estimates, and source summaries. |
| [Corrected benchmark comparison](results/host-b/corrected-benchmark-comparison-2026-11-22.csv) | AES encryption/decryption, random forest, and k-means, with per-case logs. |
| [Functional checks](results/host-b/overnight-functional-checks-2026-11-21.csv) | Prefix sum, chunked vector addition, filter-by-key, and radix sort. |
| [GDL width sweep](results/host-b/paper-scale-gdl-sweep-2026-11-21.csv) | Data for the manuscript's width-sensitivity figure. |
| [Energy regressions](findings/activation-energy-regression-2026-11-02.md) | First-fix workload comparisons. The [clock regression](results/host-b/20261105T041851710339Z-clock-energy-regression/) records results with both corrections. |
| [Pilot results](report/pilot-results.md) | Separate size/bank and shape studies, with the source ledgers for the pilot figures. |

The ledgers link to capture directories in the [Host B archive](results/host-b/). These contain logs, commands, configuration snapshots, and diagnostic drivers where available. [Evidence notes](EVIDENCE.md) document controls, provenance, and limits. [Workload mapping](findings/paper-workload-mapping-2026-11-21.md) records inputs and unresolved settings. The [Host A archive](results/host-a/) contains the reproduction, histogram, downsampling, and VGG captures. The [results index](results/) links both archives. The [manuscript evidence audit](MANUSCRIPT-EVIDENCE.md) maps the comparison groups, tables, and figures to both archives and records gaps.

Functional checks compare computed outputs with a host reference or known answer. Analysis-mode runs estimate command and transfer statistics without computing the outputs. The modeled copy-plus-command subtotal excludes host processing. Keep chunked or reduced-size functional controls distinct from monolithic analytical runs.

## Capture provenance

The [publication edits manifest](results/host-b/publication-edits.tsv) identifies public capture copies with normalized checkout paths or machine labels and gives the SHA-256 hashes before and after those edits. Relative checkout paths in those records are based at the repository root. Capture-time hash inventories describe the original artifacts. The 30 October DDR4 logs were extracted from terminal output, with no recorded process exit status or wall time. The original capture tree is available at the starting research commit `5ba261da984ec2edaa4d8a078b2ca19794815feb`.

PIMeval and PIMbench are from the [UVA LavaLab upstream project](https://github.com/UVA-LavaLab/PIMeval-PIMbench) under the repository's [MIT license](../LICENSE).
