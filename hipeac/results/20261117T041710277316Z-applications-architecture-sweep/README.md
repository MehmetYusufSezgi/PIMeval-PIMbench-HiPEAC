# Cross-architecture compatibility capture — 17 November 2026

This capture ran on the current workspace host, identified in environment.json.
It is a small functional/model-availability pilot, not a performance scaling study.
All 96 cases passed the recorded upstream verifier-output checks. All cases had
completed copy/command statistics, positive command time, nonnegative command
energy, and no captured unsupported-model warnings. `modeled_metrics_usable`
means only these screening criteria; it does not establish physical accuracy.

The matrix is four launcher targets × four memory profiles × six workloads.
Commands contain all input dimensions, common synthetic geometry, four simulator
threads and verification enabled. The source library was clean rebuilt, and all
six binaries force rebuilt at -O3, C++17. builds.json records commands and statuses.
input-sha256.json fingerprints tracked library/application sources, utilities,
binaries, library and profiles. The exact runner and shared helper are archived.
Prior captures were preserved. summary.csv and validation.json are incremental
records; per-case command, log and exit-status files contain primary evidence.
Cross-profile traffic and command counts agree for each architecture/workload.

Limitations: upstream verifiers vary in strength. AXPY, vector addition and prefix
sum lack explicit success markers. GEMM only prints a verification-start marker.
Linear regression checks the intercept only. HDC checks distances, not complete
classification. Default matrix inputs are deterministic i*j % 1024 and may be
unrepresentative: ReLU lacks negative-input coverage, and generated kNN inputs
have weak class diversity. Prefix-sum's host reference omits element zero (zero
in this input). No model or benchmark source was changed for these runs.

The common logical geometry does not equalize processing resources across
architectures. Host-copy energy remains diagnostic because its dimensional audit
is unresolved. Absolute energy and hardware rankings remain unvalidated.
