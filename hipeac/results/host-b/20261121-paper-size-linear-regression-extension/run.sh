#!/usr/bin/env bash
set -eu
ulimit -v 29360128
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-paper-size-linear-regression-extension
printf 'architecture,profile,exit_code,verification\n' > "$run_dir/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
    for profile in taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini; do
        if [[ "$arch" == PIM_DEVICE_BANK_LEVEL && "$profile" == taco/DDR4_8Gb_x16_3200.ini ]]; then continue; fi
        case_name="${arch}-${profile##*/}"
        case_name="${case_name%.ini}"
        command=(/usr/bin/time -v -o "$run_dir/$case_name.time" timeout 300s
            env -i PATH=/usr/bin:/bin LC_ALL=C
            "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10
            PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
            PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
            PIMEVAL_MAX_NUM_THREADS=12 "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile"
            "$snapshot/PIMbench/linear-regression/PIM/lr_wide_reference.out" -l 1073741824 -v t)
        printf '%q ' "${command[@]}" > "$run_dir/$case_name.command"
        printf '\n' >> "$run_dir/$case_name.command"
        status=0
        "${command[@]}" > "$run_dir/$case_name.log" 2>&1 || status=$?
        verification=fail
        if [[ "$status" == 0 ]] &&
            rg -q 'Exact sums and expected coefficients verified' "$run_dir/$case_name.log" &&
            ! rg -qi 'Wrong answer|PIM-Error|assertion|not supported|warning' "$run_dir/$case_name.log"; then
            verification=pass
        fi
        printf '%s,%s,%s,%s\n' "$arch" "$profile" "$status" "$verification" >> "$run_dir/status.csv"
    done
done
