#!/usr/bin/env bash
set -eu
ulimit -v 28311552
snapshot=.hipeac-paper-scale
root=hipeac/results/host-b/20261121-vector-model-storage-retry/full-scale
for workload in vec-add prefix-sum; do
    run_dir="$root/$workload"
    mkdir -p "$run_dir"
    printf 'architecture,profile,exit_code,model_completion\n' > "$run_dir/status.csv"
    length=2147483648
    if [[ "$workload" == prefix-sum ]]; then
        length=1073741824
    fi
    for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
        for profile in taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini; do
            stem="$run_dir/$arch-${profile##*/}"
            stem="${stem%.ini}"
            command=(/usr/bin/time -v -o "$stem.time" timeout 300s
                env -i PATH=/usr/bin:/bin LC_ALL=C PIMEVAL_ANALYSIS_MODE=1
                "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10
                PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
                PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
                PIMEVAL_MAX_NUM_THREADS=4 "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile"
                "$snapshot/vector_model_storage_driver.out" "$workload" "$length")
            printf '%q ' "${command[@]}" > "$stem.command"
            printf '\n' >> "$stem.command"
            status=0
            "${command[@]}" > "$stem.log" 2>&1 || status=$?
            completion=fail
            if [[ "$status" == 0 ]] && rg -q 'PIM Command Stats' "$stem.log" &&
                ! rg -qi 'PIM-Error|assertion|not supported' "$stem.log"; then
                completion=pass
            fi
            printf '%s,%s,%s,%s\n' "$arch" "$profile" "$status" "$completion" >> "$run_dir/status.csv"
        done
    done
done
