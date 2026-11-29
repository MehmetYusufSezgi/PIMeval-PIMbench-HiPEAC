#!/usr/bin/env bash
set -eu
d=hipeac/results/host-b/20261122-corrected-ml/km-typed-model
s=.hipeac-paper-scale
output="$d/ranks-16"
printf 'points,architecture,profile,exit_code,model_completion\n' > "$output/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL; do
    settings=(env -i PATH=/usr/bin:/bin LC_ALL=C "PIMEVAL_SIM_TARGET=$arch"
        PIMEVAL_NUM_RANKS=16 PIMEVAL_MAX_NUM_THREADS=4
        PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
        PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192)
    for profile in taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini; do
        stem="$output/$arch-${profile##*/}"
        stem="${stem%.ini}"
        command=(/usr/bin/time -v -o "$stem.time" timeout 600s "${settings[@]}"
            "PIMEVAL_MEM_CONFIG=$s/configs/$profile" PIMEVAL_ANALYSIS_MODE=1 "$d/check.out" 134217728)
        printf '%q ' "${command[@]}" > "$stem.command"
        code=0 result=fail
        "${command[@]}" > "$stem.log" 2>&1 || code=$?
        if [[ "$code" == 0 ]] && rg -q 'Model trace completed' "$stem.log" &&
            ! rg -qi 'PIM-Error|Abort|unimplemented|model not available|not supported' "$stem.log"; then result=pass; fi
        printf '%s,%s,%s,%s,%s\n' 134217728 "$arch" "$profile" "$code" "$result" >> "$output/status.csv"
    done
done
