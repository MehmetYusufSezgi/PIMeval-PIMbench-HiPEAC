#!/usr/bin/env bash
set -eu
snapshot=.hipeac-paper-scale
root=hipeac/results/host-b/20261121-aes-corrected-model
profiles=(taco/DDR4_8Gb_x16_3200.ini lpddr/LPDDR4_8Gb_x16_2400.ini gddr/GDDR5_8Gb_x32.ini taco/HBM2_8Gb_x128.ini)
architectures=(PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP)

run_aes() {
    local dir="$1" name="$2" phase="$3" arch="$4" profile="$5" ranks="$6" blocks="$7" analysis="$8"
    local stem="$dir/$name" status=0 marker="Known-answer block verified"
    if [[ "$analysis" == 1 ]]; then marker="Completed AES model"; fi
    local command=(/usr/bin/time -v -o "$stem.time" timeout 300s
        env -i PATH=/usr/bin:/bin LC_ALL=C "PIMEVAL_ANALYSIS_MODE=$analysis"
        "PIMEVAL_SIM_TARGET=$arch" "PIMEVAL_NUM_RANKS=$ranks"
        PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
        PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
        PIMEVAL_MAX_NUM_THREADS=4 "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile"
        "$snapshot/aes_model_driver.out" "$phase" "$blocks")
    printf '%q ' "${command[@]}" > "$stem.command"
    printf '\n' >> "$stem.command"
    "${command[@]}" > "$stem.log" 2>&1 || status=$?
    if [[ "$status" == 0 ]] && rg -q "$marker" "$stem.log" &&
        ! rg -qi 'PIM-Error|assertion|not supported|unimplemented|perf energy model not available' "$stem.log"; then
        printf '%s,%s,%d,pass\n' "$arch" "$profile" "$status"
    else
        printf '%s,%s,%d,fail\n' "$arch" "$profile" "$status"
    fi
}

for phase in encrypt decrypt; do
    control="$root/control/$phase"
    mkdir -p "$control"
    printf 'architecture,profile,exit_code,outcome\n' > "$control/status.csv"
    for arch in "${architectures[@]}"; do
        run_aes "$control" "$arch-functional" "$phase" "$arch" "${profiles[0]}" 10 1 0 >> "$control/status.csv"
        run_aes "$control" "$arch-model" "$phase" "$arch" "${profiles[0]}" 10 1 1 >> "$control/status.csv"
        diff -u <(rg 'TOTAL +-+' "$control/$arch-functional.log") <(rg 'TOTAL +-+' "$control/$arch-model.log") > "$control/$arch.diff"
    done
    for ranks in 10 16; do
        dir="$root/$phase-ranks-$ranks"
        mkdir -p "$dir"
        printf 'architecture,profile,exit_code,model_completion\n' > "$dir/status.csv"
        for arch in "${architectures[@]}"; do
            if [[ "$ranks" == 16 && "$arch" != PIM_DEVICE_BANK_LEVEL ]]; then continue; fi
            for profile in "${profiles[@]}"; do
                name="$arch-${profile##*/}"
                # The stock benchmark adds one padding block to a block-aligned 1 GiB input.
                run_aes "$dir" "${name%.ini}" "$phase" "$arch" "$profile" "$ranks" 67108865 1 >> "$dir/status.csv"
            done
        done
    done
done
