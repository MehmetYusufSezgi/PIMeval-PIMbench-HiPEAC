#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-paper-size-filter-pim-modeled
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot/util" -I"$snapshot/libpimeval/include" \
    "$run_dir/filter_trace_driver.cpp" "$snapshot/model-storage-lib/lib/libpimeval.a" \
    -pthread -o "$snapshot/filter_trace_driver.out"
