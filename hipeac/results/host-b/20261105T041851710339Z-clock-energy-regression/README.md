# Clock-period energy workload regression

12/12 cases passed the recorded checks.

First-fix reference: `hipeac/results/host-b/20261102T040725003575Z-energy-regression`. The predicted change scales only the activation/precharge terms. The comparison allows 0.000001 mJ for the difference of two rounded totals and requires exact agreement when the model predicts zero change. See validation.json for each case, summary.csv for parsed statistics, and the raw .log files. Missing/malformed output is a failure, even if the launcher returns zero.

The source revision, working changes, input hashes, profile snapshots, exact commands and runner copy identify this run. Simulator wall time is measured on the host and differs from modeled copy/PIM command time. Positive energy and unchanged reference results do not establish physical accuracy.
