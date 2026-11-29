#!/usr/bin/env bash
set -eu
run_dir=hipeac/results/host-b/20261121-vector-model-storage-retry
snapshot=.hipeac-paper-scale
control=hipeac/results/host-b/20261121-vector-analysis-mode-controls
make -C "$snapshot/model-storage-lib" -j4 > "$run_dir/library-build.log" 2>&1
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot/util" -I"$snapshot/libpimeval/include" \
    "$control/vector_model_driver.cpp" "$snapshot/model-storage-lib/lib/libpimeval.a" \
    -pthread -o "$snapshot/vector_model_storage_driver.out"
