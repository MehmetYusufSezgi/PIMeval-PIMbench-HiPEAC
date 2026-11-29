#!/usr/bin/env bash
set -eu
ulimit -v 28311552
ulimit -c 0
d=hipeac/results/host-b/20261122-corrected-ml/km-full
s=.hipeac-paper-scale
build=(g++ -O3 -std=c++17 -I"$s/util" -I"$s/libpimeval/include" "$d/check.cpp"
    "$s/libpimeval/lib/libpimeval.a" -pthread -o "$d/check.out")
printf '%q ' "${build[@]}" > "$d/build.command"
"${build[@]}" > "$d/build.log" 2>&1
printf 'points,architecture,profile,exit_code,verification,model_coverage\n' > "$d/status.csv"
for profile in taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini; do
    stem="$d/${profile##*/}"
    stem="${stem%.ini}"
    command=(/usr/bin/time -v -o "$stem.time" timeout 900s env -i PATH=/usr/bin:/bin LC_ALL=C
        PIMEVAL_SIM_TARGET=PIM_DEVICE_BANK_LEVEL PIMEVAL_NUM_RANKS=10 PIMEVAL_MAX_NUM_THREADS=12
        PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
        PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
        "PIMEVAL_MEM_CONFIG=$s/configs/$profile" stdbuf -oL "$d/check.out" 134217728)
    printf '%q ' "${command[@]}" > "$stem.command"
    status=0 result=fail coverage=available
    "${command[@]}" > "$stem.log" 2>&1 || status=$?
    if [[ "$status" == 0 ]] && rg -q 'Reference verified' "$stem.log" && ! rg -qi 'abort|pim-error' "$stem.log"; then
        result=pass
    fi
    if rg -qi 'unimplemented|model not available|not supported' "$stem.log"; then coverage=incomplete; fi
    printf '%s,PIM_DEVICE_BANK_LEVEL,%s,%s,%s,%s\n' 134217728 "$profile" "$status" "$result" "$coverage" >> "$d/status.csv"
    if [[ "$result" != pass ]]; then exit 1; fi
done
