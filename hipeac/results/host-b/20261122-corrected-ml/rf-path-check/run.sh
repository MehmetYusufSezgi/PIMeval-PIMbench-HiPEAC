#!/usr/bin/env bash
set -eu
d=hipeac/results/host-b/20261122-corrected-ml/rf-path-check
s=.hipeac-paper-scale
printf 'workload,size,architecture,profile,exit_code,verification,model_coverage\n' > "$d/status.csv"
for app in rf; do
    compile=(g++ -O3 -std=c++17 -I"$s/util" -I"$s/libpimeval/include" "$d/$app.cpp"
        "$s/libpimeval/lib/libpimeval.a" -pthread -o "$d/$app.out")
    printf '%q ' "${compile[@]}" > "$d/$app.build.command"
    "${compile[@]}" > "$d/$app.build.log" 2>&1
    size=2000
    if [[ "$app" == km ]]; then size=1048576; fi
    for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
        for profile in taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini; do
            stem="$d/$app-$arch-${profile##*/}"
            stem="${stem%.ini}"
            command=(/usr/bin/time -v -o "$stem.time" timeout 300s env -i PATH=/usr/bin:/bin LC_ALL=C
                "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10 PIMEVAL_MAX_NUM_THREADS=4
                PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
                PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
                "PIMEVAL_MEM_CONFIG=$s/configs/$profile" "$d/$app.out" "$size")
            printf '%q ' "${command[@]}" > "$stem.command"
            code=0 result=fail model=available
            "${command[@]}" > "$stem.log" 2>&1 || code=$?
            if [[ "$code" == 0 ]] && rg -q 'Reference verified' "$stem.log" &&
                ! rg -qi 'PIM-Error|Abort' "$stem.log"; then result=pass; fi
            if rg -qi 'unimplemented|model not available|not supported' "$stem.log"; then model=incomplete; fi
            printf '%s,%s,%s,%s,%s,%s,%s\n' "$app" "$size" "$arch" "$profile" "$code" "$result" "$model" >> "$d/status.csv"
        done
    done
done
