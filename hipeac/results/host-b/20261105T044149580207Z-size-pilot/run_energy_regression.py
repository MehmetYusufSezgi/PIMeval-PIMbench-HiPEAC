#!/usr/bin/env python3
"""Repeat the 12 bounded smoke cases and compare with the original raw logs.

Pass --clock-fix to compare with the November 2 first-fix workload captures.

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
from configparser import ConfigParser, Error as ConfigError
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path


ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "libpimeval").is_dir() and (parent / "PIMbench").is_dir())
ORIGINAL = "19ae831ccb522af8e66cad73677655d6e676d764"
FIRST_FIX = ROOT / "hipeac/results/host-b/20261102T040725003575Z-energy-regression"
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
CLOCK_COMMANDS = {
    "axpy": {"scaled_add.int32.h": 1},
    "gemv": {"broadcast.int32.h": 1, "scaled_add.int32.h": 32},
    "gemm": {"broadcast.int32.h": 8, "mul_scalar.int32.h": 128, "add.int32.h": 128},
}
# Bank-level energy per core and per pass for the one-region smoke cases.
# Scaled add uses three split terms and one combined term. Multiply scalar
# uses two split terms and one combined term. Add uses three split terms.
ACT_PRE_PAIRS = {
    "broadcast.int32.h": 1, "scaled_add.int32.h": 4,
    "mul_scalar.int32.h": 3, "add.int32.h": 3,
}
SMOKE_CORES = 128
MJ_PER_PJ = Decimal("1e-9")
# Each total has six decimal places, so their difference can be off by one
# unit in the last place. A zero model delta requires exact printed agreement.
ENERGY_PRINT_UNIT_MJ = Decimal("0.000001")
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


def parse_log(text, memory, kernel, *, banks=128, expected_traffic=None):
    """Require verification evidence and completed statistics, even with exit 0."""
    if ERROR.search(text):
        raise ValueError("a numerical mismatch or execution error was printed")
    protocol = PROFILES[memory][0]
    required = [
        "Memory Protocol: " + protocol,
        "Current Device = PIM_FUNCTIONAL, Simulation Target = PIM_DEVICE_BANK_LEVEL",
        f"#ranks = 1, #banksPerRank = {banks}, #subarraysPerBank = 32, "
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
    if expected_traffic is None:
        expected_traffic = CASES[kernel][1:]
    if (h2d, d2h, int(count)) != expected_traffic:
        raise ValueError("unexpected traffic or command count")
    if d2d != 0 or int(total) != h2d + d2h:
        raise ValueError("unexpected device-to-device traffic or total bytes")
    return dict(h2d_bytes=h2d, d2h_bytes=d2h, total_copy_bytes=int(total),
                pim_command_count=int(count), copy_runtime_ms=Decimal(copy_ms),
                pim_command_runtime_ms=Decimal(pim_ms),
                copy_energy_mj=Decimal(copy_mj), pim_command_energy_mj=Decimal(pim_mj))


def check_clock_command_mix(text, kernel):
    table = text.split("PIM Command Stats:", 1)[1].split("TOTAL -", 1)[0]
    counts = {name: int(count) for name, count in re.findall(
        r"^[ \t]+(\S+)\s*:\s*(\d+)[ \t]+", table, re.M)}
    if counts != CLOCK_COMMANDS[kernel]:
        raise ValueError("unexpected PIM command breakdown for " + kernel)


def clock_profile(ini):
    profile = ConfigParser(inline_comment_prefixes=(";", "#"))
    profile.read_string(ini.decode())
    timing, power = profile["timing"], profile["power"]
    idd0 = Decimal(power["IDD0"])
    act_pre_before = Decimal(power["VDD"]) * (
        (idd0 - Decimal(power["IDD3N"])) * Decimal(timing["tRAS"]) +
        (idd0 - Decimal(power["IDD2N"])) * Decimal(timing["tRP"]))
    return Decimal(timing["tCK"]), act_pre_before


def clock_energy_delta(profile, kernel):
    tck, act_pre_before = profile
    pairs = SMOKE_CORES * sum(count * ACT_PRE_PAIRS[command]
                             for command, count in CLOCK_COMMANDS[kernel].items())
    return pairs * act_pre_before * (tck - 1) * MJ_PER_PJ


def compare(old, new, memory, expected_delta=None):
    checks = {
        "traffic_and_command_counts_unchanged": all(
            old[key] == new[key] for key in
            ("h2d_bytes", "d2h_bytes", "total_copy_bytes", "pim_command_count")),
        "modeled_times_unchanged_to_printed_precision": all(
            old[key] == new[key] for key in ("copy_runtime_ms", "pim_command_runtime_ms")),
        "copy_energy_unchanged_to_printed_precision": old["copy_energy_mj"] == new["copy_energy_mj"],
        "nonnegative_energy": new["copy_energy_mj"] >= 0 and new["pim_command_energy_mj"] >= 0,
    }
    if expected_delta is not None:
        observed_delta = new["pim_command_energy_mj"] - old["pim_command_energy_mj"]
        tolerance = ENERGY_PRINT_UNIT_MJ if expected_delta else Decimal(0)
        checks["command_energy_delta_matches_clock_model"] = (
            abs(observed_delta - expected_delta) <= tolerance)
    elif memory in ("ddr4", "hbm2"):
        checks["reference_command_energy_unchanged"] = (
            old["pim_command_energy_mj"] == new["pim_command_energy_mj"])
    else:
        checks["corrected_command_energy_increased"] = (
            new["pim_command_energy_mj"] > old["pim_command_energy_mj"])
    return checks


def main():
    args = sys.argv[1:]
    if args in (["--help"], ["-h"]):
        print(__doc__)
        return 0
    clock_fix = args == ["--clock-fix"]
    if args and not clock_fix:
        raise ValueError("usage: run_energy_regression.py [--clock-fix]")
    old_results = {}
    reference_paths = []
    clock_profiles = {}
    for memory, (_, config) in PROFILES.items():
        current = (ROOT / config).read_bytes()
        baseline = subprocess.check_output(["git", "show", ORIGINAL + ":" + config], cwd=ROOT)
        if current != baseline:
            raise ValueError("memory profile changed from the original baseline: " + config)
        if clock_fix:
            snapshot = FIRST_FIX / (memory + ".ini")
            if snapshot.read_bytes() != current:
                raise ValueError("memory profile differs from the first-fix capture: " + config)
            reference_paths.append(snapshot)
            clock_profiles[memory] = clock_profile(current)
        for kernel in CASES:
            binary = ROOT / "PIMbench" / kernel / "PIM" / (kernel + ".out")
            if not binary.is_file():
                raise ValueError("build the benchmark first: " + str(binary))
            if clock_fix:
                label = kernel + "-" + memory
                path = FIRST_FIX / (label + ".log")
                status = FIRST_FIX / (label + ".exit-status")
                if status.read_text().strip() != "0":
                    raise ValueError("first-fix launcher did not pass: " + label)
                reference_paths.append(status)
            else:
                path = original_log(memory, kernel)
            reference_paths.append(path)
            log = path.read_text()
            old_results[memory, kernel] = parse_log(log, memory, kernel)
            if clock_fix:
                check_clock_command_mix(log, kernel)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    suffix = "-clock-energy-regression" if clock_fix else "-energy-regression"
    run = ROOT / "hipeac/results/host-b" / (stamp + suffix)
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
    for path in reference_paths:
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
                log = (run / (label + ".log")).read_text()
                new = parse_log(log, memory, kernel)
                old = old_results[memory, kernel]
                expected_delta = None
                if clock_fix:
                    check_clock_command_mix(log, kernel)
                    expected_delta = clock_energy_delta(clock_profiles[memory], kernel)
                checks = compare(old, new, memory, expected_delta)
                report.update(checks=checks, passed=all(checks.values()))
                row = dict(memory=memory, workload=kernel, **new)
                if clock_fix:
                    energy = dict(
                        first_fix_pim_command_energy_mj=str(old["pim_command_energy_mj"]),
                        expected_pim_command_energy_delta_mj=str(expected_delta),
                        observed_pim_command_energy_delta_mj=str(
                            new["pim_command_energy_mj"] - old["pim_command_energy_mj"]),
                        delta_tolerance_mj=str(ENERGY_PRINT_UNIT_MJ if expected_delta else 0))
                    report.update(energy)
                    row.update(energy)
                else:
                    row["original_pim_command_energy_mj"] = old["pim_command_energy_mj"]
                row.update(simulator_wall_seconds=elapsed, passed=report["passed"])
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
    validation = dict(
        expected_cases=12, observed_cases=len(reports), passed_cases=passed, cases=reports,
        scope="Bounded regression; no claim of physical energy calibration")
    title = "Activation-energy workload regression"
    reference = "Original logs are retained in their earlier directories."
    if clock_fix:
        validation["reference_directory"] = str(FIRST_FIX.relative_to(ROOT))
        title = "Clock-period energy workload regression"
        reference = ("First-fix reference: `" + validation["reference_directory"] + "`. "
                     "The predicted change scales only the activation/precharge terms. "
                     "The comparison allows 0.000001 mJ for the difference of two rounded "
                     "totals and requires exact agreement when the model predicts zero change.")
    (run / "validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    (run / "README.md").write_text(
        "# " + title + "\n\n"
        + "{0}/12 cases passed the recorded checks.\n\n".format(passed)
        + reference + " See validation.json "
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
    except (OSError, ValueError, ConfigError, subprocess.CalledProcessError) as error:
        print("ERROR: " + str(error), file=sys.stderr)
        sys.exit(1)
