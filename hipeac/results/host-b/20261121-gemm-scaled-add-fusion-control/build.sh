#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-gemm-scaled-add-fusion-control
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot/util" -I"$snapshot/libpimeval/include" \
    "$run_dir/gemm_scaled_add_driver.cpp" "$snapshot/libpimeval/lib/libpimeval.a" \
    -pthread -o "$snapshot/PIMbench/gemm/PIM/gemm_scaled_add_driver.out"
