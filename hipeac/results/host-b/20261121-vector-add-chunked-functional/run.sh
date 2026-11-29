#!/usr/bin/env bash
set -eu
ulimit -c 0
ulimit -v 28311552
d=hipeac/results/host-b/20261121-vector-add-chunked-functional
snapshot=.hipeac-paper-scale
build=(g++ -O3 -std=c++17 -I"$snapshot/util" -I"$snapshot/libpimeval/include"
    "$d/check.cpp" "$snapshot/libpimeval/lib/libpimeval.a" -pthread -o "$d/check.out")
printf '%q ' "${build[@]}" > "$d/build.command"
"${build[@]}" > "$d/build.log" 2>&1
printf 'elements,architecture,profile,exit_code\n' > "$d/status.csv"
for length in 1048576 2147483648; do
    for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
        for profile in taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini; do
            if [[ "$length" == 1048576 && "$profile" != taco/DDR4_8Gb_x16_3200.ini ]]; then continue; fi
            chunk=134217728
            if [[ "$length" == 1048576 ]]; then chunk="$length"; fi
            stem="$d/$length-$arch-${profile##*/}"
            stem="${stem%.ini}"
            command=(/usr/bin/time -v -o "$stem.time" timeout 900s env -i PATH=/usr/bin:/bin LC_ALL=C
                "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10 PIMEVAL_MAX_NUM_THREADS=12
                PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
                PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
                "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile" "$d/check.out" "$length" "$chunk")
            printf '%q ' "${command[@]}" > "$stem.command"
            printf '\n' >> "$stem.command"
            status=0
            "${command[@]}" > "$stem.log" 2>&1 || status=$?
            if [[ "$status" == 0 ]] && ! rg -q "Verified every sum: $length" "$stem.log"; then status=1; fi
            printf '%s,%s,%s,%s\n' "$length" "$arch" "$profile" "$status" >> "$d/status.csv"
            if [[ "$status" != 0 ]]; then exit "$status"; fi
        done
    done
done
