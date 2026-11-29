#!/usr/bin/env bash
set -eu
snapshot="$PWD/.hipeac-paper-scale"
run_dir=hipeac/results/host-b/20261121-aes-round-key-audit/pim-round-trip
source="$snapshot/aes_pim_encrypt_decrypt_diagnostic.cpp"
patch --silent -o "$source" "$snapshot/PIMbench/aes/PIM/aes.cpp" "$run_dir/round_key.patch"
command=(g++ -O3 -std=c++17 -I"$snapshot/util" -I"$snapshot/PIMbench/aes/PIM"
    -I"$snapshot/libpimeval/include" "-DAES_SOURCE=\"$source\"" "$run_dir/check.cpp"
    "$snapshot/PIMbench/aes/PIM/PIMAuxilary.cpp" "$snapshot/libpimeval/lib/libpimeval.a"
    -pthread -o "$snapshot/aes_pim_encrypt_decrypt_diagnostic.out")
printf '%q ' "${command[@]}" > "$run_dir/build.command"
"${command[@]}" > "$run_dir/build.log" 2>&1
printf 'architecture,encryption_and_decryption_verified\n' > "$run_dir/status.csv"
for arch in PIM_DEVICE_BANK_LEVEL PIM_DEVICE_FULCRUM PIM_DEVICE_BITSIMD_V_AP; do
    command=(env -i PATH=/usr/bin:/bin LC_ALL=C "PIMEVAL_SIM_TARGET=$arch" PIMEVAL_MAX_NUM_THREADS=4
        "$snapshot/aes_pim_encrypt_decrypt_diagnostic.out")
    printf '%q ' "${command[@]}" > "$run_dir/$arch.command"
    "${command[@]}" > "$run_dir/$arch.log" 2>&1
    ciphertext=$(sed -n 's/^Ciphertext: //p' "$run_dir/$arch.log")
    status=fail
    if [[ "$ciphertext" == "$(cat "$run_dir/../openssl.txt")" ]] && rg -q "Decryption verified" "$run_dir/$arch.log"; then status=pass; fi
    printf '%s,%s\n' "$arch" "$status" >> "$run_dir/status.csv"
done
