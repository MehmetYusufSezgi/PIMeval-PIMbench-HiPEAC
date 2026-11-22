#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
ulimit -c 0
ulimit -v 28311552
g++ -O3 -std=c++17 -Wall -Wextra host_gather.cpp -o host_gather.out > build.log 2>&1
printf 'pairs,scratch_ints,exit_code\n' > status.csv
for pairs in 1048576 2147483648; do
    scratch=1073741824
    if [[ "$pairs" == 1048576 ]]; then scratch=1048576; fi
    command=(/usr/bin/time -v -o "$pairs.time" timeout 900s ./host_gather.out "$pairs" "$scratch")
    printf '%q ' "${command[@]}" > "$pairs.command"
    printf '\n' >> "$pairs.command"
    status=0
    "${command[@]}" > "$pairs.log" 2>&1 || status=$?
    printf '%s,%s,%s\n' "$pairs" "$scratch" "$status" >> status.csv
    if [[ "$status" != 0 ]]; then exit "$status"; fi
done
