#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
root=hipeac/results/host-b/20261121-paper-size-filter-pim-modeled
profiles=(taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini)
architectures=(PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP)

run_filter() {
    local directory="$1" arch="$2" ranks="$3" profile="$4" count="$5" mode="$6" name="$7"
    local stem="$directory/$name" status=0 marker="PIM Command Stats"
    if [[ "$mode" == 0 ]]; then marker="Filter bitmap verified"; fi
    local command=(/usr/bin/time -v -o "$stem.time" timeout 120s
        env -i PATH=/usr/bin:/bin LC_ALL=C "PIMEVAL_ANALYSIS_MODE=$mode"
        "PIMEVAL_SIM_TARGET=$arch" "PIMEVAL_NUM_RANKS=$ranks"
        PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
        PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
        PIMEVAL_MAX_NUM_THREADS=4 "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile"
        "$snapshot/filter_trace_driver.out" "$count")
    printf '%q ' "${command[@]}" > "$stem.command"
    printf '\n' >> "$stem.command"
    "${command[@]}" > "$stem.log" 2>&1 || status=$?
    if [[ "$status" == 0 ]] && rg -q "$marker" "$stem.log" &&
        ! rg -qi 'wrong answer|PIM-Error|assertion|not supported|unimplemented' "$stem.log"; then
        printf '%s,%s,%d,pass\n' "$arch" "$profile" "$status"
    else
        printf '%s,%s,%d,fail\n' "$arch" "$profile" "$status"
    fi
}

mkdir -p "$root/control"
for arch in "${architectures[@]}"; do
    for mode in 0 1; do
        run_filter "$root/control" "$arch" 10 "${profiles[0]}" 1024 "$mode" "$arch-$mode" >> "$root/control/status.csv"
    done
    diff -u <(rg 'TOTAL +-+' "$root/control/$arch-0.log") <(rg 'TOTAL +-+' "$root/control/$arch-1.log") > "$root/control/$arch.diff"
done
for ranks in 10 16; do
    directory="$root/ranks-$ranks"
    mkdir -p "$directory"
    printf 'architecture,profile,exit_code,model_completion\n' > "$directory/status.csv"
    for arch in "${architectures[@]}"; do
        if [[ "$ranks" == 16 && "$arch" != PIM_DEVICE_BANK_LEVEL ]]; then continue; fi
        for profile in "${profiles[@]}"; do
            stem="$arch-${profile##*/}"
            run_filter "$directory" "$arch" "$ranks" "$profile" 2147483648 1 "${stem%.ini}" >> "$directory/status.csv"
        done
    done
done
