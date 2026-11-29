#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-paper-size-gemv-modeled
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot/util" -I"$snapshot/libpimeval/include" \
    "$run_dir/gemv_repeated_model_driver.cpp" "$snapshot/libpimeval/lib/libpimeval.a" \
    -pthread -o "$snapshot/PIMbench/gemv/PIM/gemv_repeated_model_driver.out"
