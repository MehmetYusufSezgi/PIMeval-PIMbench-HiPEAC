#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-bank-128gib-linear-regression-modeled
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot/util" -I"$snapshot/libpimeval/include" \
    "$run_dir/lr_trace_driver.cpp" "$snapshot/model-storage-lib/lib/libpimeval.a" \
    -pthread -o "$snapshot/lr_trace_driver.out"
