#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-paper-size-gemv-modeled
printf 'architecture,profile,exit_code,model_completion\n' > "$run_dir/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
    for profile in taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini; do
        case_name="${arch}-${profile##*/}"
        case_name="${case_name%.ini}"
        command=(/usr/bin/time -v -o "$run_dir/$case_name.time" timeout 300s
            env -i PATH=/usr/bin:/bin LC_ALL=C PIMEVAL_ANALYSIS_MODE=1 "HIPEAC_GEMV_REPETITIONS=${HIPEAC_GEMV_REPETITIONS:-1024}"
            "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10
            PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
            PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
            PIMEVAL_MAX_NUM_THREADS=4 "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile"
            "$snapshot/PIMbench/gemv/PIM/gemv_repeated_model_driver.out" -r 4096 -d 4096 -v f)
        printf '%q ' "${command[@]}" > "$run_dir/$case_name.command"
        printf '\n' >> "$run_dir/$case_name.command"
        status=0
        "${command[@]}" > "$run_dir/$case_name.log" 2>&1 || status=$?
        verification=fail
        if [[ "$status" == 0 ]] &&
            rg -q 'PIM Command Stats' "$run_dir/$case_name.log" &&
            ! rg -qi 'Wrong answer|PIM-Error|assertion|not supported' "$run_dir/$case_name.log"; then
            verification=pass
        fi
        printf '%s,%s,%s,%s\n' "$arch" "$profile" "$status" "$verification" >> "$run_dir/status.csv"
    done
done
