#!/usr/bin/env bash
set -eu
d=hipeac/results/host-b/20261122-corrected-aes-horizontal/allocator-check
s=.hipeac-paper-scale
python3 -B "$d/prepare.py"
make -C "$s/aes-first-free-lib" -j4 > "$d/library-build.log" 2>&1
g++ -O3 -std=c++17 -I"$s" -I"$s/libpimeval/include" -I"$s/util" -I"$s/PIMbench/aes/PIM" \
    hipeac/results/host-b/20261121-aes-corrected-model/check.cpp "$s/aes_model_aux.cpp" \
    "$s/aes-first-free-lib/lib/libpimeval.a" -pthread -o "$d/model.out"
