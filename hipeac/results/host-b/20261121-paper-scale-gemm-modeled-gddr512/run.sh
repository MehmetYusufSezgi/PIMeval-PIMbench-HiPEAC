#!/usr/bin/env bash
set -eu
ulimit -v 6291456
snapshot=.hipeac-paper-scale
run_dir=hipeac/results/host-b/20261121-paper-scale-gemm-modeled-gddr512
printf 'architecture,profile,exit_code,model_completion\n' > "$run_dir/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL; do
    for profile in hipeac/results/host-b/20261121-axpy-gddr-gdl-sensitivity/GDDR5_8Gb_x32_BL16.ini; do
        case_name="${arch}-${profile##*/}"
        case_name="${case_name%.ini}"
        command=(/usr/bin/time -v -o "$run_dir/$case_name.time" timeout 900s
            env -i PATH=/usr/bin:/bin LC_ALL=C PIMEVAL_ANALYSIS_MODE=1
            "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10
            PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
            PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
            PIMEVAL_MAX_NUM_THREADS=4 "PIMEVAL_MEM_CONFIG=$profile"
            "$snapshot/PIMbench/gemm/PIM/gemm.out" -r 16384 -d 4096 -z 16384 -v f)
        printf '%q ' "${command[@]}" > "$run_dir/$case_name.command"
        printf '\n' >> "$run_dir/$case_name.command"
        status=0
        "${command[@]}" > "$run_dir/$case_name.log" 2>&1 || status=$?
        verification=fail
        if [[ "$status" == 0 ]] &&
            rg -q 'PIM Command Stats' "$run_dir/$case_name.log" &&
            ! rg -qi 'Wrong answer|Incorrect Result|PIM-Error|assertion|not supported' "$run_dir/$case_name.log"; then
            verification=pass
        fi
        printf '%s,%s,%s,%s\n' "$arch" "$profile" "$status" "$verification" >> "$run_dir/status.csv"
    done
done
