#!/usr/bin/env bash
set -eu
snapshot="$PWD/.hipeac-paper-scale"
run_dir=hipeac/results/host-b/20261121-aes-round-key-audit
patch --silent -o "$snapshot/aes_odd_round_diagnostic.cpp" "$snapshot/PIMbench/aes/PIM/aes.cpp" "$run_dir/round_key_test.patch"
for mode in stock odd-round-key; do
    source="$snapshot/PIMbench/aes/PIM/aes.cpp"
    if [[ "$mode" == odd-round-key ]]; then
        source="$snapshot/aes_odd_round_diagnostic.cpp"
    fi
    command=(g++ -O3 -std=c++17 -I"$snapshot/util" -I"$snapshot/PIMbench/aes/PIM" -I"$snapshot/libpimeval/include"
        "-DAES_SOURCE=\"$source\"" "$run_dir/check.cpp"
        "$snapshot/PIMbench/aes/PIM/PIMAuxilary.cpp" "$snapshot/libpimeval/lib/libpimeval.a" -pthread -o "$snapshot/aes_$mode.out")
    printf '%q ' "${command[@]}" > "$run_dir/$mode.command"
    "${command[@]}" > "$run_dir/$mode.build.log" 2>&1
    "$snapshot/aes_$mode.out" > "$run_dir/$mode.txt"
done
printf '00112233445566778899aabbccddeeff' | xxd -r -p |
    openssl enc -aes-256-ecb -nosalt -nopad \
      -K 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f |
    xxd -p > "$run_dir/openssl.txt"
cmp "$run_dir/openssl.txt" "$run_dir/odd-round-key.txt"
if cmp -s "$run_dir/openssl.txt" "$run_dir/stock.txt"; then
    exit 1
fi
