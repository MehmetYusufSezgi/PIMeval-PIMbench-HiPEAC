# Reproducing the HiPEAC study

Run these commands in Bash from the repository root with a C++17 compiler and Python 3.8 or later.

## Current PC checkpoint

Build with both energy fixes applied. Clean the library before compiling so the build includes the parameter-header changes.

```bash
make -C libpimeval clean
make -C libpimeval -j4
make -C PIMbench/axpy/PIM -j4
make -C PIMbench/gemv/PIM -j4
make -C PIMbench/gemm/PIM -j4
```

Stop and save the output if any build fails. For the archived original runs, libpimeval used PIM_SIM_TARGET=PIM_DEVICE_NONE; app_launcher.py selects bank-level PIM at runtime with target 3.

Run the clock regression against the archived first-fix results, then reproduce the two PC experiments.

```bash
python3 -B hipeac/scripts/run_energy_regression.py --clock-fix
python3 -B hipeac/scripts/run_size_pilot.py
python3 -B hipeac/scripts/run_size_pilot.py --tier large-64
python3 -B hipeac/scripts/run_size_pilot.py --tier shape-128
```

The expected pass counts are 12, 36, 12 and 32. Compare the modeled results and verification against the Ekin captures linked below. Host wall time depends on the machine.

## Original DDR4 baseline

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

## Original LPDDR4, GDDR5 and HBM2 smoke checks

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

## Historical first-fix workload regression

The clean rebuild and parameter check passed on the Ekin PC on 2 November 2026. This command reproduces the historical stage with only the LPDDR/GDDR activation cycle-count fix. Use the `--clock-fix` command in the current checkpoint above for the build with both corrections.

```bash
python3 hipeac/scripts/run_energy_regression.py
```

The runner executes AXPY 1024, GEMV 64 x 32 and GEMM (32 x 16) x (16 x 8) for DDR4, LPDDR4, GDDR5 and HBM2, using target 3, the original geometry, four simulator threads and verification enabled. It checks that the four INIs match the pinned baseline before running. Original raw logs under results/2026-10-30-ekin-ddr4 and results/20261030T043406Z-ekin-memory-smoke must be present.

Expected: 12/12 cases pass. For each case it requires zero launcher status, expected verification/configuration markers, no printed numerical mismatch, expected traffic/command counts, and completed statistics. It compares modeled times and copy energy exactly at their printed precision. DDR4/HBM2 command energy should be unchanged; LPDDR4/GDDR5 command energy should increase and all new total command energies should be nonnegative. AXPY/GEMM verification evidence is still limited to their original verifiers' output.

Each run creates a fresh UTC timestamped results directory with the source parent revision, working-tree diff, source/binary/config/baseline hashes, INI snapshots, exact commands, raw logs, exit statuses, per-case validation.json and summary.csv. A copy of the runner is included. Simulator wall time is measured separately from analytical copy/command time. Existing results are never overwritten. A nonzero runner exit or fewer than 12 passing cases requires inspection before claiming success.

The runner captures uncommitted source changes as well as the parent commit. It does not rebuild, commit, push, update PROGRESS.md automatically or establish physical energy calibration. Save its outcome and review the logs before the next commit.

Runner validation in the assistant environment: parsed all 12 original logs, then exercised simulated successful output and deliberate negative-energy, zero-exit numerical-mismatch, timing-change, reference-energy-change and missing-statistics cases. Each injected fault caused a failure. A modified INI was rejected before execution. These checks validate the collection/comparison tool; they are not actual corrected PIM workload runs on either PC.

## Current-checkout parameter audit

After the completed clean rebuild, collect the expanded parameter table and unit-sensitivity observations:

```bash
python3 hipeac/scripts/audit_memory_parameters.py
```

This compiles the new C++ inspector against the current library and saves a fresh results directory. Four original profiles and four temporary copies with doubled tCK are inspected. Production profiles and simulator source are unchanged. An exit status of zero means the collection completed; it does not clear the open energy-unit/provenance questions. See findings/memory-parameter-audit-2026-11-02.md for interpretation. Preserve the collector output together with its actual private source revision before any further model changes.

## Separate activation/precharge clock-unit correction

The Ekin audit recorded at results/20261102T044229042932Z-parameter-audit reproduced the missing clock dependence in all four activation/precharge parameter classes. The clock-period correction multiplies the three affected energy getters by tCK. Run the clean rebuild and comparison with the correction applied.

```bash
bash hipeac/scripts/check_clock_energy_fix.sh \
    hipeac/results/20261102T044229042932Z-parameter-audit
```

This clean rebuilds the library and the three executables, retaining build logs and exit statuses, then invokes the audit with --compare-to. Expected: all four row-read and combined ACT/PRE ratios are 2, and the eight-row clock-unit comparison reports PASS. It checks the converted components against the old values times tCK, unchanged timing/bandwidth/read-write/background getters and original INI fields, nonnegativity and the sum identity. Outputs remain in fresh timestamped directories.

After that clean rebuild, use the clock-specific workload comparison against the November 2 first-fix capture.

```bash
python3 -B hipeac/scripts/run_energy_regression.py --clock-fix
```

Expected: 12/12 cases pass. This mode predicts the change in PIM-command energy from the activation/precharge terms, with exact printed agreement for HBM2. The Ekin evidence is under [results/20261105T041851710339Z-clock-energy-regression](results/20261105T041851710339Z-clock-energy-regression).

## Size and bank-count comparison

With the same clean both-fixes build, the default pilot runs 36 cases. The `large-64` tier runs the 12 additional cases at 65,536 outputs and 64 banks.

```bash
python3 -B hipeac/scripts/run_size_pilot.py
python3 -B hipeac/scripts/run_size_pilot.py --tier large-64
```

Each invocation writes a fresh capture. The Ekin [36-case run](results/20261105T042535409674Z-size-pilot) and [12-case run](results/20261105T044149580207Z-size-pilot) form the [combined 48-case matrix](results/size-bank-matrix-2026-11-05.csv). The [pilot findings and copy audit](findings/clock-regression-copy-audit-and-size-pilot-2026-11-05.md) describe the workload shapes, transfer-energy limitation and expected command-time scaling.

## GEMV and GEMM shape sweep

Use the validated build with both energy fixes. The sweep holds the output
row count at 32,768 and the bank count at 128. It uses one rank and all four
original memory profiles. Vary one workload dimension at a time.

| Workload | Inner dimension | Output columns |
| --- | --- | --- |
| GEMV | 16, 64, 256 | 1 |
| GEMM, inner dimension sweep | 8, 32, 128 | 8 |
| GEMM, output width sweep | 32 | 2, 8, 32 |

```bash
python3 -B hipeac/scripts/run_size_pilot.py --tier shape-128
```

Expected result is 32 passing cases. The four profiles each run eight unique
shapes, including the original GEMV and GEMM shapes as controls. The shared
GEMM control runs once per profile. The largest inner dimension is 256, so
with the benchmark's generated operands bounded by 1,023, the maximum dot
product is 267,911,424 and fits in INT32.

The runner checks numerical verification output, traffic, and command
count. It records the inner dimension and output columns in `summary.csv`
and writes a new timestamped `*-shape-sweep` directory. Compare the control
rows with `mid-128` in the initial matrix. For GEMM, the current benchmark
streams the left matrix again for each output column, so the output-width
sweep measures that implementation's transfer and command scaling.

The [Ekin shape capture](results/20261106T040600853459Z-shape-sweep)
passed 32/32. Its modeled results match the local sweep, and all eight
repeated cases agree with the initial `mid-128` values at printed precision.
