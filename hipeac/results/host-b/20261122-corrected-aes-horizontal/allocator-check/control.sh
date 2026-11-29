#!/usr/bin/env bash
set -eu
d=hipeac/results/host-b/20261122-corrected-aes-horizontal/allocator-check
s=.hipeac-paper-scale
printf 'phase,architecture,variant,exit_code\n' > "$d/status.csv"
for phase in encrypt decrypt; do
    for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM; do
        for mode in original cached; do
            exe="$s/aes_model_driver.out"
            if [[ "$mode" == cached ]]; then exe="$d/model.out"; fi
            stem="$d/$phase-$arch-$mode"
            command=(/usr/bin/time -v -o "$stem.time" timeout 300s env -i PATH=/usr/bin:/bin LC_ALL=C
                "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_ANALYSIS_MODE=1 PIMEVAL_NUM_RANKS=10
                PIMEVAL_MAX_NUM_THREADS=4 PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
                PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
                "PIMEVAL_MEM_CONFIG=$s/configs/taco/DDR4_8Gb_x16_3200.ini" "$exe" "$phase" 1048576)
            printf '%q ' "${command[@]}" > "$stem.command"
            code=0
            "${command[@]}" > "$stem.log" 2>&1 || code=$?
            printf '%s,%s,%s,%s\n' "$phase" "$arch" "$mode" "$code" >> "$d/status.csv"
            [[ "$code" == 0 ]] && rg -q 'Completed AES model' "$stem.log"
        done
        diff -u <(sed -n '/^Data Copy Stats:/,/^Completed AES model/p' "$d/$phase-$arch-original.log") \
            <(sed -n '/^Data Copy Stats:/,/^Completed AES model/p' "$d/$phase-$arch-cached.log") \
            > "$d/$phase-$arch.diff"
    done
done
