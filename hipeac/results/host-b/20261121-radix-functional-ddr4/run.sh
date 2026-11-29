#!/usr/bin/env bash
set -eu
ulimit -c 0
ulimit -v 14680064
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-radix-functional-ddr4
printf 'architecture,profile,exit_code,verification\n' > "$run_dir/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL; do
    for profile in taco/DDR4_8Gb_x16_3200.ini; do
        case_name="${arch}-${profile##*/}"
        case_name="${case_name%.ini}"
        command=(/usr/bin/time -v -o "$run_dir/$case_name.time" timeout 14400s
            env -i PATH=/usr/bin:/bin LC_ALL=C
            "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10
            PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
            PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
            PIMEVAL_MAX_NUM_THREADS=12 "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile"
            "$snapshot/PIMbench/radix-sort/PIM/radix-sort.out" -n 134217728 -v t)
        printf '%q ' "${command[@]}" > "$run_dir/$case_name.command"
        printf '\n' >> "$run_dir/$case_name.command"
        status=0
        "${command[@]}" > "$run_dir/$case_name.log" 2>&1 || status=$?
        verification=fail
        if [[ "$status" == 0 ]] &&
            rg -q 'All correct!' "$run_dir/$case_name.log" &&
            ! rg -qi 'Wrong answer|PIM-Error|assertion|not supported|warning' "$run_dir/$case_name.log"; then
            verification=pass
        fi
        printf '%s,%s,%s,%s\n' "$arch" "$profile" "$status" "$verification" >> "$run_dir/status.csv"
    done
done
