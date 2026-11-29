#!/usr/bin/env python3
"""Run the HiPEAC bank-level size, bank-count, and shape comparisons."""

import argparse
import csv
import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import run_energy_regression as regression


TIERS = {
    "mid-128": (32768, 128),
    "large-128": (65536, 128),
    "mid-64": (32768, 64),
    "large-64": (65536, 64),
    "shape-128": (32768, 128),
}
PILOT_TIERS = ("mid-128", "large-128", "mid-64")
TIMEOUT_SECONDS = 180


def workloads(size):
    # Traffic is payload bytes. GEMV uploads 64 columns. GEMM applies eight
    # GEMVs, each with 32 column uploads and multiply/add pairs.
    return (
        ("axpy", ["-l", str(size)], (8 * size, 4 * size, 1)),
        ("gemv", ["-r", str(size), "-d", "64"], (4 * size * 64, 4 * size, 65)),
        ("gemm", ["-r", str(size), "-d", "32", "-z", "8"],
         (4 * size * 32 * 8, 4 * size * 8, 520)),
    )


def shape_workloads(rows):
    for inner in (16, 64, 256):
        yield ("gemv", ["-r", str(rows), "-d", str(inner)],
               (4 * rows * inner, 4 * rows, inner + 1),
               dict(inner_dimension=inner, output_columns=1))

    for inner, columns in ((8, 8), (32, 8), (128, 8), (32, 2), (32, 32)):
        # GEMM streams the left matrix again for each output column.
        yield ("gemm", ["-r", str(rows), "-d", str(inner), "-z", str(columns)],
               (4 * rows * inner * columns, 4 * rows * columns, columns * (2 * inner + 1)),
               dict(inner_dimension=inner, output_columns=columns))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tier", choices=TIERS,
                        help="run one tier; shape-128 varies GEMV and GEMM shapes")
    args = parser.parse_args()
    selected_tiers = (args.tier,) if args.tier else PILOT_TIERS
    shape_sweep = args.tier == "shape-128"
    root = regression.ROOT
    scripts = Path(__file__).resolve().parent
    sources = ["libpimeval", "PIMbench/axpy/PIM", "PIMbench/gemv/PIM",
               "PIMbench/gemm/PIM", "util", "app_launcher.py", "Makefile.common"]
    binaries = {
        kernel: f"PIMbench/{kernel}/PIM/{kernel}.out" for kernel in regression.CASES
    }
    profiles = [config for _, config in regression.PROFILES.values()]
    for config in profiles:
        pinned = subprocess.check_output(
            ["git", "show", regression.ORIGINAL + ":" + config], cwd=root)
        if (root / config).read_bytes() != pinned:
            raise ValueError("memory profile differs from the pinned baseline: " + config)

    inputs = set(regression.git("ls-files", *sources).splitlines())
    inputs.update(["libpimeval/lib/libpimeval.a", *binaries.values(), *profiles])
    runners = [scripts / Path(__file__).name, scripts / "run_energy_regression.py"]
    inputs.update(str(path.relative_to(root)) for path in runners)
    hashes = {path: regression.sha256(root / path) for path in sorted(inputs)}
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("PIMEVAL_")}
    environment["LC_ALL"] = "C"

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    suffix = "-shape-sweep" if shape_sweep else "-size-pilot"
    run = root / "hipeac/results/host-b" / (stamp + suffix)
    run.mkdir(parents=True, exist_ok=False)
    print("Saving results to " + str(run.relative_to(root)), flush=True)
    (run / "commit.txt").write_text(regression.git("rev-parse", "HEAD"))
    (run / "working-tree.txt").write_text(regression.git("status", "--short"))
    (run / "source-changes.patch").write_text(regression.git("diff", "HEAD", "--", *sources))
    (run / "input-sha256.json").write_text(json.dumps(hashes, indent=2) + "\n")
    (run / "environment.json").write_text(json.dumps(dict(
        host=platform.node(), platform=platform.platform(), python=sys.version,
        locale="C", inherited_pimeval_overrides=False, timeout_seconds=TIMEOUT_SECONDS,
        tiers=selected_tiers,
        wall_time_scope="launcher, simulator and host verification"), indent=2) + "\n")
    for path in runners:
        shutil.copyfile(path, run / path.name)
    for memory, (_, config) in regression.PROFILES.items():
        shutil.copyfile(root / config, run / (memory + ".ini"))

    reports, rows = [], []
    for tier in selected_tiers:
        size, banks = TIERS[tier]
        cases = tuple(shape_workloads(size)) if shape_sweep else tuple(
            (kernel, workload_args, traffic, {})
            for kernel, workload_args, traffic in workloads(size))
        common = regression.COMMON.copy()
        common[common.index("--ba") + 1] = str(banks)
        for memory, (_, config) in regression.PROFILES.items():
            for kernel, workload_args, traffic, shape in cases:
                label = f"{tier}-{memory}-{kernel}"
                if shape:
                    label += f"-k{shape['inner_dimension']}-n{shape['output_columns']}"
                command = [sys.executable, "app_launcher.py", "3", binaries[kernel],
                           "--mem-config", config, *common, "--load-balance", "1",
                           *workload_args, "-v", "t"]
                (run / (label + ".command.txt")).write_text(shlex.join(command) + "\n")
                log = run / (label + ".log")
                report = dict(case=label, tier=tier, memory=memory, workload=kernel,
                              output_length=size, banks_per_rank=banks, passed=False, **shape)
                started = time.perf_counter()
                try:
                    with log.open("w") as stream:
                        result = subprocess.run(
                            command, cwd=root, env=environment, stdout=stream,
                            stderr=subprocess.STDOUT, timeout=TIMEOUT_SECONDS)
                    report["exit_status"] = result.returncode
                except subprocess.TimeoutExpired:
                    report["exit_status"] = "timeout"
                report["simulator_wall_seconds"] = time.perf_counter() - started
                (run / (label + ".exit-status")).write_text(str(report["exit_status"]) + "\n")
                try:
                    if report["exit_status"] != 0:
                        raise ValueError("launcher status " + str(report["exit_status"]))
                    stats = regression.parse_log(
                        log.read_text(), memory, kernel, banks=banks, expected_traffic=traffic)
                    stats["reported_copy_energy_mj_diagnostic"] = stats.pop("copy_energy_mj")
                    report["passed"] = True
                    rows.append({**report, **stats})
                    print(f"PASS {label}", flush=True)
                except ValueError as error:
                    report["error"] = str(error)
                    print(f"FAIL {label}: {error}", flush=True)
                reports.append(report)

    if rows:
        with (run / "summary.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (run / "validation.json").write_text(json.dumps(dict(
        expected_cases=len(reports), passed_cases=len(rows), cases=reports), indent=2) + "\n")
    print(f"\n{len(rows)}/{len(reports)} cases passed. Results: {run.relative_to(root)}", flush=True)
    return 0 if len(rows) == len(reports) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print("ERROR: " + str(error), file=sys.stderr)
        sys.exit(1)
