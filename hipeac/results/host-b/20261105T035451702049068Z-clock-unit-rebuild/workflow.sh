#!/usr/bin/env bash
# Clean rebuild, retain logs, and compare the clock-unit parameter correction
# with a previously captured audit. Run from any directory; reference paths
# are interpreted relative to the repository root unless absolute.
set -euo pipefail

if [[ "$#" -ne 1 ]]; then
    printf 'Usage: bash hipeac/scripts/check_clock_energy_fix.sh <before-audit-directory>\n' >&2
    exit 2
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$script_dir/../.."
reference="$1"
if [[ ! -f "$reference/parameters.csv" || ! -f "$reference/ini-values.json" ]]; then
    printf 'Reference audit is missing parameters.csv or ini-values.json: %s\n' "$reference" >&2
    exit 2
fi

build_dir="hipeac/results/host-b/$(date -u +%Y%m%dT%H%M%S%NZ)-clock-unit-rebuild"
mkdir -p hipeac/results/host-b
mkdir "$build_dir"
git rev-parse HEAD > "$build_dir/parent-commit.txt"
git status --short > "$build_dir/working-tree.txt"
git diff HEAD -- libpimeval/src > "$build_dir/source-changes.patch"
printf '%s\n' "$reference" > "$build_dir/reference-audit.txt"
cp "$script_dir/check_clock_energy_fix.sh" "$build_dir/workflow.sh"

run_logged() {
    local name="$1"
    shift
    local status=0
    "$@" 2>&1 | tee "$build_dir/$name.log" || status=$?
    printf '%s\n' "$status" > "$build_dir/$name.exit-status"
    return "$status"
}

run_logged clean-library make -C libpimeval clean
run_logged build-library make -C libpimeval -j4
for kernel in axpy gemv gemm; do
    run_logged "build-$kernel" make -C "PIMbench/$kernel/PIM" -j4
done
run_logged clock-audit python3 hipeac/scripts/audit_memory_parameters.py --compare-to "$reference"
printf '\nClock-unit parameter check passed. Rebuild logs: %s\n' "$build_dir"
printf 'Corrected workload runs and the remaining energy/provenance audit are still pending.\n'
