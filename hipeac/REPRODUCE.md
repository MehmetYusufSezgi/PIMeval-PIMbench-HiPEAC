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

The first nine runs are recorded under results/20261030T043406Z-ekin-memory-smoke. Their functional checks passed; LPDDR/GDDR energy results require the correction described below. Repeat into a new directory after rebuilding the corrected model.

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

## Activation-energy correction and regression

The separate correction changes the IDD0 multiplier from tRP to tRAS in the LPDDR and GDDR activation getters. It aligns them with DDR/HBM and the existing combined getter. This repairs internal consistency; timing-unit conventions and physical energy calibration remain separate audit work.

After applying the correction and recording the code revision, force a clean rebuild: the original library Makefile does not list headers as object dependencies.

```bash
make -C libpimeval clean
make -C libpimeval -j4
make -C PIMbench/axpy/PIM -j4
make -C PIMbench/gemv/PIM -j4
make -C PIMbench/gemm/PIM -j4
```

Run the diagnostic added by the correction patch:

```bash
g++ -std=c++17 -O2 -Ilibpimeval/src \
    hipeac/diagnostics/check_activation_energy.cpp \
    -Llibpimeval/lib -lpimeval -o /tmp/hipeac-check-activation-energy

/tmp/hipeac-check-activation-energy \
    configs/taco/DDR4_8Gb_x16_3200.ini \
    configs/lpddr/LPDDR4_8Gb_x16_2400.ini \
    configs/gddr/GDDR5_8Gb_x32.ini \
    configs/hbm/HBM2_8Gb_x128.ini
```

Expected after correction: nonnegative=1 and consistent=1 for all four profiles, exit status zero. The original model fails these checks for LPDDR4 and GDDR5. Repeat both workload sections above; check numerical outputs, timing/traffic stability and corrected energy separately. The parameter diagnostic alone does not replace those end-to-end checks.

## Automated corrected-workload regression

The clean rebuild and parameter check passed on the Ekin PC on 2 November 2026. After that rebuild, use the fixed smoke runner in place of manually repeating the earlier workload loops. It requires Python 3.8 or later and only the standard library; the Ekin PC has Python 3.10.

```bash
python3 hipeac/scripts/run_energy_regression.py
```

The runner executes AXPY 1024, GEMV 64 x 32 and GEMM (32 x 16) x (16 x 8) for DDR4, LPDDR4, GDDR5 and HBM2, using target 3, the original geometry, four simulator threads and verification enabled. It checks that the four INIs match the pinned baseline before running. Original raw logs under results/2026-10-30-ekin-ddr4 and results/20261030T043406Z-ekin-memory-smoke must be present.

Expected: 12/12 cases pass. For each case it requires zero launcher status, expected verification/configuration markers, no printed numerical mismatch, expected traffic/command counts, and completed statistics. It compares modeled times and copy energy exactly at their printed precision. DDR4/HBM2 command energy should be unchanged; LPDDR4/GDDR5 command energy should increase and all new total command energies should be nonnegative. AXPY/GEMM verification evidence is still limited to their original verifiers' output.

Each run creates a fresh UTC timestamped results directory with the source parent revision, working-tree diff, source/binary/config/baseline hashes, INI snapshots, exact commands, raw logs, exit statuses, per-case validation.json and summary.csv. A copy of the runner is included. Simulator wall time is measured separately from analytical copy/command time. Existing results are never overwritten. A nonzero runner exit or fewer than 12 passing cases requires inspection before claiming success.

The runner captures uncommitted source changes as well as the parent commit. It does not rebuild, commit, push, update PROGRESS.md automatically or establish physical energy calibration. Save its outcome and review the logs before the next commit.

Runner validation in the assistant environment: parsed all 12 original logs, then exercised simulated successful output and deliberate negative-energy, zero-exit numerical-mismatch, timing-change, reference-energy-change and missing-statistics cases. Each injected fault caused a failure. A modified INI was rejected before execution. These checks validate the collection/comparison tool; they are not actual corrected PIM workload runs on either PC.
