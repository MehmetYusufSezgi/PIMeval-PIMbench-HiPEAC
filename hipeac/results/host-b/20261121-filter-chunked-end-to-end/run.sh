#!/usr/bin/env bash
set -eu
ulimit -c 0
ulimit -v 28311552
d=hipeac/results/host-b/20261121-filter-chunked-end-to-end
snapshot=.hipeac-paper-scale
build=(g++ -O3 -std=c++17 -I"$snapshot/util" -I"$snapshot/libpimeval/include"
    "$d/check.cpp" "$snapshot/libpimeval/lib/libpimeval.a" -pthread -o "$d/check.out")
printf '%q ' "${build[@]}" > "$d/build.command"
"${build[@]}" > "$d/build.log" 2>&1
printf 'pairs,scratch_ints,exit_code\n' > "$d/status.csv"
for size in 1048576 2147483648; do
    scratch=1073741824
    if [[ "$size" == 1048576 ]]; then scratch=1048576; fi
    stem="$d/$size"
    command=(/usr/bin/time -v -o "$stem.time" timeout 1800s env -i PATH=/usr/bin:/bin LC_ALL=C
        PIMEVAL_MAX_NUM_THREADS=12 PIMEVAL_SIM_TARGET=PIM_DEVICE_BANK_LEVEL PIMEVAL_NUM_RANKS=10
        PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
        PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
        "PIMEVAL_MEM_CONFIG=$snapshot/configs/taco/DDR4_8Gb_x16_3200.ini"
        "$d/check.out" "$size" "$scratch")
    printf '%q ' "${command[@]}" > "$stem.command"
    printf '\n' >> "$stem.command"
    status=0
    "${command[@]}" > "$stem.log" 2>&1 || status=$?
    printf '%s,%s,%s\n' "$size" "$scratch" "$status" >> "$d/status.csv"
    if [[ "$status" != 0 ]]; then exit "$status"; fi
done
