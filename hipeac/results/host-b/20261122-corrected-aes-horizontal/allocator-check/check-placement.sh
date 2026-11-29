#!/usr/bin/env bash
set -eu
set -o pipefail
d=hipeac/results/host-b/20261122-corrected-aes-horizontal/allocator-check
s=.hipeac-paper-scale
printf 'phase,architecture,variant,region_count,region_sha256\n' > "$d/placement.csv"
for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM; do
    for phase in encrypt decrypt; do
        reference=
        for variant in original cached; do
            exe="$s/aes_model_driver.out"
            if [[ "$variant" == cached ]]; then exe="$d/model.out"; fi
            command=(env -i PATH=/usr/bin:/bin LC_ALL=C "PIMEVAL_SIM_TARGET=$arch"
                PIMEVAL_ANALYSIS_MODE=1 PIMEVAL_DEBUG=8 PIMEVAL_NUM_RANKS=10
                PIMEVAL_MAX_NUM_THREADS=4 PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
                PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
                "PIMEVAL_MEM_CONFIG=$s/configs/taco/DDR4_8Gb_x16_3200.ini" "$exe" "$phase" 8192)
            stem="$d/placement-$phase-$arch-$variant"
            printf '%q ' "${command[@]}" > "$stem.command"
            "${command[@]}" | rg 'PIM-Region' > "$stem.regions"
            hash=$(sha256sum "$stem.regions" | cut -d ' ' -f1)
            printf '%s,%s,%s,%s,%s\n' "$phase" "$arch" "$variant" "$(wc -l < "$stem.regions")" "$hash" >> "$d/placement.csv"
            if [[ "$variant" == original ]]; then reference=$hash; else [[ "$hash" == "$reference" ]]; fi
            rm "$stem.regions"
        done
    done
done
