#!/usr/bin/env bash
set -eu
run_dir=hipeac/results/host-b/20261121-radix-resource-calibration
binary=.hipeac-paper-scale/PIMbench/radix-sort/PIM/radix-sort.out
profile=.hipeac-paper-scale/configs/taco/DDR4_8Gb_x16_3200.ini
printf 'elements,threads,exit_code,verification\n' > "$run_dir/status.csv"
for size in 1048576 4194304; do
    for threads in 4 12; do
        stem="$run_dir/n${size}-t${threads}"
        command=(timeout 120s /usr/bin/time -v -o "$stem.time"
            env -i PATH=/usr/bin:/bin LC_ALL=C
            PIMEVAL_SIM_TARGET=PIM_DEVICE_BANK_LEVEL PIMEVAL_NUM_RANKS=10
            PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
            PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
            "PIMEVAL_MAX_NUM_THREADS=$threads" "PIMEVAL_MEM_CONFIG=$profile"
            "$binary" -n "$size" -v t)
        printf '%q ' "${command[@]}" > "$stem.command"
        printf '\n' >> "$stem.command"
        status=0
        "${command[@]}" > "$stem.log" 2>&1 || status=$?
        verification=fail
        if [[ "$status" == 0 ]] && rg -q 'All correct!' "$stem.log" &&
            ! rg -qi 'Wrong answer|PIM-Error|assertion|not supported|warning' "$stem.log"; then
            verification=pass
        fi
        printf '%s,%s,%s,%s\n' "$size" "$threads" "$status" "$verification" >> "$run_dir/status.csv"
    done
done
