# Ekin DDR4 baseline evidence — 30 October 2026

Code revision at execution: 19ae831ccb522af8e66cad73677655d6e676d764, branch hipeac-study.

Provenance:

- environment.txt and build-*.log were extracted from the terminal transcript uploaded by the user on 30 October 2026.
- axpy-ddr4.log, gemv-ddr4.log and gemm-ddr4.log are copies of the subsequent terminal output supplied in the conversation.
- Shell prompts and typed shell commands are excluded from the extracted log files; trailing whitespace is removed. These are transcript-derived evidence, not files independently collected on the assistant's machine.
- Original captures remain on the user's PC under ../hipeac-results/ekin/baseline/.
- Process exit codes and simulator wall-clock durations were not included in the supplied evidence; no values are invented.
- summary.csv preserves the printed runtime/energy precision. Runtime columns are milliseconds; energy columns are millijoules.
- run-metadata.json records the known settings and verification limitations. See ../../REPRODUCE.md for exact commands.

The original simulator, benchmark and memory-profile source was unchanged for these runs. These are correctness/smoke checks, not final performance comparisons.
