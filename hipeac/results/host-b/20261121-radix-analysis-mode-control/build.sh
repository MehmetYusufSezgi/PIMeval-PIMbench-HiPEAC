#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-radix-analysis-mode-control
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot/util" -I"$snapshot/libpimeval/include" \
    "$run_dir/radix_model_driver.cpp" "$snapshot/libpimeval/lib/libpimeval.a" \
    -pthread -o "$snapshot/PIMbench/radix-sort/PIM/radix_model_driver.out"
