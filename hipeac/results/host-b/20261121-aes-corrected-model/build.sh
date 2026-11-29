#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
root=hipeac/results/host-b/20261121-aes-corrected-model
python3 -B "$root/prepare.py"
g++ -std=c++17 -O3 -Wall -Wextra -Wno-unused-parameter \
    -I"$snapshot" -I"$snapshot/libpimeval/include" -I"$snapshot/util" -I"$snapshot/PIMbench/aes/PIM" \
    "$root/check.cpp" "$snapshot/aes_model_aux.cpp" "$snapshot/model-storage-lib/lib/libpimeval.a" \
    -pthread -o "$snapshot/aes_model_driver.out"
