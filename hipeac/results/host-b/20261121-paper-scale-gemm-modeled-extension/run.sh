#!/usr/bin/env bash
set -eu
ulimit -v 6291456
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-paper-scale-gemm-modeled-extension
profiles=(
    taco/DDR4_8Gb_x16_3200.ini
    lpddr/LPDDR4_8Gb_x16_2400.ini
    gddr/GDDR5_8Gb_x32.ini
    taco/HBM2_8Gb_x128.ini
)

run_case() {
    local arch="$1" profile="$2"
    local stem="$run_dir/$arch-${profile##*/}"
    stem="${stem%.ini}"
    local command=(/usr/bin/time -v -o "$stem.time" timeout 900s
        env -i PATH=/usr/bin:/bin LC_ALL=C PIMEVAL_ANALYSIS_MODE=1
        "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10
        PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
        PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
        PIMEVAL_MAX_NUM_THREADS=4 "PIMEVAL_MEM_CONFIG=$snapshot/configs/$profile"
        "$snapshot/PIMbench/gemm/PIM/gemm.out" -r 16384 -d 4096 -z 16384 -v f)
    printf '%q ' "${command[@]}" > "$stem.command"
    printf '\n' >> "$stem.command"
    local status=0 completion=fail
    "${command[@]}" > "$stem.log" 2>&1 || status=$?
    if [[ "$status" == 0 ]] && rg -q 'TOTAL.+134234112' "$stem.log" &&
        ! rg -qi 'PIM-Error|assertion|not supported' "$stem.log"; then
        completion=pass
    fi
    printf '%s,%s,%s,%s\n' "$arch" "$profile" "$status" "$completion" > "$stem.status"
}

jobs=()
for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
    for profile in "${profiles[@]}"; do
        if [[ "$arch" == PIM_DEVICE_BANK_LEVEL && "$profile" == "${profiles[0]}" ]]; then
            continue
        fi
        run_case "$arch" "$profile" &
        jobs+=("$!")
        if (( ${#jobs[@]} == 3 )); then
            for pid in "${jobs[@]}"; do wait "$pid"; done
            jobs=()
        fi
    done
done
for pid in "${jobs[@]}"; do wait "$pid"; done

printf 'architecture,profile,exit_code,model_completion\n' > "$run_dir/status.csv"
cat "$run_dir/"*.status >> "$run_dir/status.csv"
