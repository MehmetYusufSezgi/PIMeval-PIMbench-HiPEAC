#!/usr/bin/env bash
set -eu
d=hipeac/results/host-b/20261122-corrected-aes-horizontal/parallel-block-control
s=.hipeac-paper-scale
python3 -B -c 'import random,sys; rng=random.Random(2211); sys.stdout.buffer.write(bytes(rng.randrange(256) for _ in range(65536)))' > "$d/input.bin"
openssl enc -aes-256-ecb -nosalt -nopad \
    -K 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f \
    -in "$d/input.bin" -out "$d/openssl.bin"
g++ -std=c++17 -O3 -I"$s" -I"$s/util" -I"$s/libpimeval/include" -I"$s/PIMbench/aes/PIM" \
    "$d/check.cpp" "$s/PIMbench/aes/PIM/PIMAuxilary.cpp" \
    "$s/libpimeval/lib/libpimeval.a" -pthread -o "$d/check.out" > "$d/build.log" 2>&1
printf 'architecture,blocks,exit_code\n' > "$d/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
    stem="$d/$arch"
    cmd=(/usr/bin/time -v -o "$stem.time" timeout 300s env -i PATH=/usr/bin:/bin LC_ALL=C
        "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_NUM_RANKS=10 PIMEVAL_MAX_NUM_THREADS=4
        PIMEVAL_NUM_BANK_PER_RANK=128 PIMEVAL_NUM_SUBARRAY_PER_BANK=16
        PIMEVAL_NUM_ROW_PER_SUBARRAY=4096 PIMEVAL_NUM_COL_PER_SUBARRAY=8192
        "PIMEVAL_MEM_CONFIG=$s/configs/taco/DDR4_8Gb_x16_3200.ini"
        "$d/check.out" "$d/input.bin" "$d/openssl.bin")
    printf '%q ' "${cmd[@]}" > "$stem.command"
    code=0
    "${cmd[@]}" > "$stem.log" 2>&1 || code=$?
    printf '%s,%s,%s\n' "$arch" 4096 "$code" >> "$d/status.csv"
    [[ "$code" == 0 ]] && rg -q 'verified for 4096 blocks' "$stem.log"
done
sha256sum "$d/"{check.cpp,run.sh,input.bin,openssl.bin} > "$d/sha256.txt"
