#!/usr/bin/env bash
set -eu
run_dir=hipeac/results/host-b/20261121-ml-kernel-cause-audit
snapshot=.hipeac-paper-scale
printf 'kernel,architecture,exit_code\n' > "$run_dir/km_mask_and_sum_status.csv"
for kernel in km_mask_and_sum; do
    define=AUDIT_KMEANS
    if [[ "$kernel" == rf ]]; then define=AUDIT_RF; fi
    command=(g++ -O3 -std=c++17 "-D$define" -I"$snapshot/util" -I"$snapshot/libpimeval/include"
        "$run_dir/${kernel}_check.cpp" "$snapshot/libpimeval/lib/libpimeval.a"
        -pthread -o "$snapshot/${kernel}_diagnostic.out")
    printf '%q ' "${command[@]}" > "$run_dir/$kernel.build.command"
    "${command[@]}" > "$run_dir/$kernel.build.log" 2>&1
    for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
        result=0
        command=(env -i PATH=/usr/bin:/bin LC_ALL=C
            "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_MAX_NUM_THREADS=4
            "$snapshot/${kernel}_diagnostic.out")
        printf '%q ' "${command[@]}" > "$run_dir/$kernel-$arch.command"
        "${command[@]}" > "$run_dir/$kernel-$arch.log" 2>&1 || result=$?
        printf '%s,%s,%s\n' "$kernel" "$arch" "$result" >> "$run_dir/km_mask_and_sum_status.csv"
    done
done
