# Reproducing the first checks

Run these commands in Bash from the repository root.

## Build

```bash
make -C libpimeval -j4
make -C PIMbench/axpy/PIM -j4
make -C PIMbench/gemv/PIM -j4
make -C PIMbench/gemm/PIM -j4
```

Stop and save the output if any build fails. For the archived original runs, libpimeval used PIM_SIM_TARGET=PIM_DEVICE_NONE; app_launcher.py selects bank-level PIM at runtime with target 3.

## DDR4 baseline

```bash
set -o pipefail
run_dir="hipeac/results/$(date -u +%Y%m%dT%H%M%SZ)-ekin-ddr4"
mkdir -p "$run_dir"
git rev-parse HEAD > "$run_dir/commit.txt"
git status --short > "$run_dir/working-tree.txt"

common_args=(
    --mem-config configs/taco/DDR4_8Gb_x16_3200.ini
    --ra 1 --ba 128 --sa 32 --ro 1024 --co 8192
    --max-threads 4
)

python3 app_launcher.py 3 PIMbench/axpy/PIM/axpy.out \
    "${common_args[@]}" -l 1024 -v t \
    2>&1 | tee "$run_dir/axpy-ddr4.log"

python3 app_launcher.py 3 PIMbench/gemv/PIM/gemv.out \
    "${common_args[@]}" -r 64 -d 32 -v t \
    2>&1 | tee "$run_dir/gemv-ddr4.log"

python3 app_launcher.py 3 PIMbench/gemm/PIM/gemm.out \
    "${common_args[@]}" -r 32 -d 16 -z 8 -v t \
    2>&1 | tee "$run_dir/gemm-ddr4.log"
```

Use the same environment/toolchain record as the archived environment.txt, or collect a new one when changing platforms.

## Next: LPDDR4, GDDR5 and HBM2

These checks have not been run in the recorded evidence yet.

```bash
set -o pipefail
run_dir="hipeac/results/$(date -u +%Y%m%dT%H%M%SZ)-ekin-memory-smoke"
mkdir -p "$run_dir"
git rev-parse HEAD > "$run_dir/commit.txt"
git status --short > "$run_dir/working-tree.txt"

run_case() {
    local smoke_kernel="$1"
    shift
    python3 app_launcher.py 3 "PIMbench/$smoke_kernel/PIM/$smoke_kernel.out" \
        --mem-config "$memory_config" \
        --ra 1 --ba 128 --sa 32 --ro 1024 --co 8192 \
        --max-threads 4 "$@" -v t \
        2>&1 | tee "$run_dir/$smoke_kernel-$memory_label.log"
}

for entry in \
    "lpddr4 configs/lpddr/LPDDR4_8Gb_x16_2400.ini" \
    "gddr5 configs/gddr/GDDR5_8Gb_x32.ini" \
    "hbm2 configs/hbm/HBM2_8Gb_x128.ini"
do
    read -r memory_label memory_config <<< "$entry"
    run_case axpy -l 1024 || break
    run_case gemv -r 64 -d 32 || break
    run_case gemm -r 32 -d 16 -z 8 || break
done
```

The loop stops on a failing process/pipeline status. Numerical mismatches still require output inspection because the original verifiers do not consistently return failure.

Expected evidence: GEMV prints Correct Answer!!; GEMM reaches Starting verification......; AXPY/GEMM report no Wrong answer, Incorrect Result, Abort, PIM-Error or assertion failure. All cases must reach their final statistics. The three kernels should copy 12288, 8448 and 17408 bytes in total, respectively, for these fixed cases.

Save verified results and failures with their revision and settings. Keep modeled copy/command runtimes separate from simulator wall time.
