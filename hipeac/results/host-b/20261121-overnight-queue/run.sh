#!/usr/bin/env bash
set -eu
root=hipeac/results/host-b
queue="$root/20261121-overnight-queue"

wait_for_ledger() {
    local ledger="$1" expected_lines="$2"
    timeout 17000s bash -c '
        until [[ -s "$1" ]] && {
            [[ "$(wc -l < "$1")" -ge "$2" ]] ||
                tail -1 "$1" | rg -q ",[1-9][0-9]*$"
        }; do sleep 10; done
    ' _ "$ledger" "$expected_lines"
}

run_stage() {
    local stage="$1" status=0
    date -Is > "$queue/$stage.start"
    bash "$root/20261121-$stage/run.sh" > "$queue/$stage.runner.log" 2>&1 || status=$?
    printf '%s,%s,%d\n' "$(date -Is)" "$stage" "$status" >> "$queue/status.csv"
    python3 -B hipeac/scripts/summarize_overnight_checks.py
}

printf 'finished_at,stage,exit_code\n' > "$queue/status.csv"
wait_for_ledger "$root/20261121-prefix-bitserial-functional/status.csv" 6
wait_for_ledger "$root/20261121-vector-add-chunked-functional/status.csv" 16
run_stage filter-chunked-end-to-end
run_stage radix-functional-ddr4
