#!/usr/bin/env python3
"""Repeat the 12 bounded smoke cases and compare with the original raw logs.

Uses only Python's standard library. Run after the clean library/benchmark
rebuild described in REPRODUCE.md. This checks a regression, not physical PIM
accuracy. It writes a new results directory and never changes the old results.
"""

import csv
import hashlib
import json
import platform
import re
import shlex
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path


ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "libpimeval").is_dir() and (parent / "PIMbench").is_dir())
ORIGINAL = "19ae831ccb522af8e66cad73677655d6e676d764"
PROFILES = {
    "ddr4": ("DDR", "configs/taco/DDR4_8Gb_x16_3200.ini"),
    "lpddr4": ("LPDDR", "configs/lpddr/LPDDR4_8Gb_x16_2400.ini"),
    "gddr5": ("GDDR", "configs/gddr/GDDR5_8Gb_x32.ini"),
    "hbm2": ("HBM", "configs/hbm/HBM2_8Gb_x128.ini"),
}
CASES = {
    "axpy": (["-l", "1024"], 8192, 4096, 1),
    "gemv": (["-r", "64", "-d", "32"], 8192, 256, 33),
    "gemm": (["-r", "32", "-d", "16", "-z", "8"], 16384, 1024, 264),
}
COMMON = ["--ra", "1", "--ba", "128", "--sa", "32", "--ro", "1024",
          "--co", "8192", "--max-threads", "4"]
NUMBER = r"([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)"
ERROR = re.compile(r"wrong\s+answer|incorrect\s+result|PIM-Error|assertion.*failed|"
                   r"terminate called|segmentation fault|traceback|\babort(?:ed)?\b", re.I)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def original_log(memory, kernel):
    directory = ("2026-10-30-ddr4-baseline" if memory == "ddr4"
                 else "20261030T043406Z-memory-smoke")
    return ROOT / "hipeac/results/host-b" / directory / (kernel + "-" + memory + ".log")


def parse_log(text, memory, kernel):
    """Require verification evidence and completed statistics, even with exit 0."""
    if ERROR.search(text):
        raise ValueError("a numerical mismatch or execution error was printed")
    protocol = PROFILES[memory][0]
    required = [
        "Memory Protocol: " + protocol,
        "Current Device = PIM_FUNCTIONAL, Simulation Target = PIM_DEVICE_BANK_LEVEL",
        "#ranks = 1, #banksPerRank = 128, #subarraysPerBank = 32, "
        "#rowsPerSubarray = 1024, #colsPerSubarray = 8192",
        "Number of Threads = 4", "Load Balanced = 1",
    ]
    if kernel == "gemv":
        required.append("Correct Answer!!")
    if kernel == "gemm":
        required.append("Starting verification......")
    for marker in required:
        if marker not in text:
            raise ValueError("missing expected output: " + marker)

    def capture(pattern, section=text):
        match = re.search(pattern, section)
        if not match:
            raise ValueError("missing or malformed statistics: " + pattern)
        return match.groups()

    h2d = int(capture(r"Host to Device\s*:\s*(\d+) bytes")[0])
    d2h = int(capture(r"Device to Host\s*:\s*(\d+) bytes")[0])
    d2d = int(capture(r"Device to Device\s*:\s*(\d+) bytes")[0])
    total, copy_ms, copy_mj = capture(
        r"TOTAL -+\s*:\s*(\d+) bytes\s+" + NUMBER +
        r" ms Estimated Runtime\s+" + NUMBER + r" mj Estimated Energy")
    if "PIM Command Stats:" not in text:
        raise ValueError("missing command statistics")
    count, pim_ms, pim_mj = capture(
        r"TOTAL -+\s*:\s*(\d+)\s+" + NUMBER + r"\s+" + NUMBER,
        text.split("PIM Command Stats:", 1)[1])
    if (h2d, d2h, int(count)) != CASES[kernel][1:]:
        raise ValueError("unexpected traffic or command count")
    if d2d != 0 or int(total) != h2d + d2h:
        raise ValueError("unexpected device-to-device traffic or total bytes")
    return dict(h2d_bytes=h2d, d2h_bytes=d2h, total_copy_bytes=int(total),
                pim_command_count=int(count), copy_runtime_ms=Decimal(copy_ms),
                pim_command_runtime_ms=Decimal(pim_ms),
                copy_energy_mj=Decimal(copy_mj), pim_command_energy_mj=Decimal(pim_mj))


def compare(old, new, memory):
    checks = {
        "traffic_and_command_counts_unchanged": all(
            old[key] == new[key] for key in
            ("h2d_bytes", "d2h_bytes", "total_copy_bytes", "pim_command_count")),
        "modeled_times_unchanged_to_printed_precision": all(
            old[key] == new[key] for key in ("copy_runtime_ms", "pim_command_runtime_ms")),
        "copy_energy_unchanged_to_printed_precision": old["copy_energy_mj"] == new["copy_energy_mj"],
        "nonnegative_energy": new["copy_energy_mj"] >= 0 and new["pim_command_energy_mj"] >= 0,
    }
    if memory in ("ddr4", "hbm2"):
        checks["reference_command_energy_unchanged"] = (
            old["pim_command_energy_mj"] == new["pim_command_energy_mj"])
    else:
        checks["corrected_command_energy_increased"] = (
            new["pim_command_energy_mj"] > old["pim_command_energy_mj"])
    return checks


def main():
    if len(sys.argv) > 1:
        if sys.argv[1:] in (["--help"], ["-h"]):
            print(__doc__)
            return 0
        raise ValueError("this fixed smoke runner takes no arguments")
    old_results = {}
    for memory, (_, config) in PROFILES.items():
        current = (ROOT / config).read_bytes()
        baseline = subprocess.check_output(["git", "show", ORIGINAL + ":" + config], cwd=ROOT)
        if current != baseline:
            raise ValueError("memory profile changed from the original baseline: " + config)
        for kernel in CASES:
            binary = ROOT / "PIMbench" / kernel / "PIM" / (kernel + ".out")
            if not binary.is_file():
                raise ValueError("build the benchmark first: " + str(binary))
            old_results[memory, kernel] = parse_log(
                original_log(memory, kernel).read_text(), memory, kernel)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run = ROOT / "hipeac/results/host-b" / (stamp + "-energy-regression")
    run.mkdir(parents=True, exist_ok=False)
    print("Saving results to " + str(run.relative_to(ROOT)), flush=True)
    (run / "commit.txt").write_text(git("rev-parse", "HEAD"))
    (run / "working-tree.txt").write_text(git("status", "--short"))
    (run / "source-changes.patch").write_text(git("diff", "HEAD", "--", "libpimeval", "PIMbench", "util", "app_launcher.py", "Makefile.common"))
    (run / "environment.json").write_text(json.dumps(dict(
        host=platform.node(), platform=platform.platform(), python=sys.version,
        modeled_times_are_not_simulator_wall_time=True), indent=2) + "\n")
    shutil.copyfile(__file__, run / "runner.py")
    hashes = {}
    source_paths = git("ls-files", "libpimeval/src", "PIMbench/axpy/PIM",
                       "PIMbench/gemv/PIM", "PIMbench/gemm/PIM", "util",
                       "app_launcher.py", "Makefile.common").splitlines()
    for path in source_paths + ["libpimeval/lib/libpimeval.a"] + [
            "PIMbench/{0}/PIM/{0}.out".format(kernel) for kernel in CASES]:
        hashes[path] = sha256(ROOT / path)
    for memory, (_, config) in PROFILES.items():
        hashes[config] = sha256(ROOT / config)
        shutil.copyfile(ROOT / config, run / (memory + ".ini"))
    for memory in PROFILES:
        for kernel in CASES:
            path = original_log(memory, kernel)
            hashes[str(path.relative_to(ROOT))] = sha256(path)
    (run / "input-sha256.json").write_text(json.dumps(hashes, indent=2) + "\n")

    reports, rows = [], []
    for memory, (_, config) in PROFILES.items():
        for kernel, (args, *_) in CASES.items():
            label = kernel + "-" + memory
            command = [sys.executable, "app_launcher.py", "3",
                       "PIMbench/{0}/PIM/{0}.out".format(kernel),
                       "--mem-config", config, *COMMON, *args, "-v", "t"]
            (run / (label + ".command.txt")).write_text(shlex.join(command) + "\n")
            print("Running " + label, flush=True)
            started = time.perf_counter()
            with (run / (label + ".log")).open("w") as output:
                result = subprocess.run(command, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT)
            elapsed = time.perf_counter() - started
            (run / (label + ".exit-status")).write_text(str(result.returncode) + "\n")
            report = dict(case=label, process_exit_code=result.returncode,
                          simulator_wall_seconds=elapsed)
            try:
                if result.returncode != 0:
                    raise ValueError("nonzero launcher exit status")
                new = parse_log((run / (label + ".log")).read_text(), memory, kernel)
                old = old_results[memory, kernel]
                checks = compare(old, new, memory)
                report.update(checks=checks, passed=all(checks.values()))
                row = dict(memory=memory, workload=kernel, **new,
                           original_pim_command_energy_mj=old["pim_command_energy_mj"],
                           simulator_wall_seconds=elapsed, passed=report["passed"])
                rows.append(row)
                print("  {0}: PIM energy {1} -> {2} mJ".format(
                    "PASS" if report["passed"] else "FAIL", old["pim_command_energy_mj"], new["pim_command_energy_mj"]), flush=True)
            except ValueError as error:
                report.update(passed=False, error=str(error))
                print("  FAIL: " + str(error), flush=True)
            reports.append(report)

    if rows:
        with (run / "summary.csv").open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    passed = sum(item["passed"] for item in reports)
    (run / "validation.json").write_text(json.dumps(dict(
        expected_cases=12, observed_cases=len(reports), passed_cases=passed, cases=reports,
        scope="Bounded regression; no claim of physical energy calibration"), indent=2) + "\n")
    (run / "README.md").write_text(
        "# Activation-energy workload regression\n\n"
        + "{0}/12 cases passed the recorded checks.\n\n".format(passed)
        + "Original logs are retained in their earlier directories. See validation.json "
        "for each case, summary.csv for parsed statistics, and the raw .log files. "
        "Missing/malformed output is a failure, even if the launcher returns zero.\n\n"
        "The source revision, working changes, input hashes, profile snapshots, exact "
        "commands and runner copy identify this run. Simulator wall time is measured "
        "on the host and differs from modeled copy/PIM command time. Positive energy "
        "and unchanged reference results do not establish physical accuracy.\n")
    print("\n{0}/12 cases passed. Results: {1}".format(passed, run.relative_to(ROOT)), flush=True)
    return 0 if passed == 12 else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print("ERROR: " + str(error), file=sys.stderr)
        sys.exit(1)
