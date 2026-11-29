#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-paper-size-linear-regression
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot/util" -I"$snapshot/libpimeval/include" \
    "$run_dir/lr_wide_reference.cpp" "$snapshot/libpimeval/lib/libpimeval.a" \
    -pthread -o "$snapshot/PIMbench/linear-regression/PIM/lr_wide_reference.out"
