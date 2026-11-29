#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-vector-model-storage-retry
printf 'workload,architecture,metrics_match\n' > "$run_dir/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
    for workload in vec-add prefix-sum; do
        stem="$run_dir/$workload-$arch"
        settings=(env -i PATH=/usr/bin:/bin LC_ALL=C
            "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10
            PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
            PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
            PIMEVAL_MAX_NUM_THREADS=4
            "PIMEVAL_MEM_CONFIG=$snapshot/configs/taco/DDR4_8Gb_x16_3200.ini")
        stock=("${settings[@]}" "$snapshot/PIMbench/$workload/PIM/$workload.out" -l 1048576 -v t)
        model=("${settings[@]}" PIMEVAL_ANALYSIS_MODE=1 "$snapshot/vector_model_storage_driver.out" "$workload" 1048576)
        printf '%q ' "${stock[@]}" > "$stem.stock.command"
        printf '%q ' "${model[@]}" > "$stem.model.command"
        "${stock[@]}" > "$stem.stock.log" 2>&1
        "${model[@]}" > "$stem.model.log" 2>&1
        match=fail
        if ! rg -qi 'Wrong answer|PIM-Error|Abort|assertion|not supported' "$stem.stock.log" "$stem.model.log" &&
           diff -u <(rg 'TOTAL +-+' "$stem.stock.log") <(rg 'TOTAL +-+' "$stem.model.log") > "$stem.diff"; then
            match=pass
        fi
        printf '%s,%s,%s\n' "$workload" "$arch" "$match" >> "$run_dir/status.csv"
    done
done
