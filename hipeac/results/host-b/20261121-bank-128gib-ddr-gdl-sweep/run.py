"""Replay the matched 128 GiB bank-level controls over the Figure 11 GDL widths."""
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import re
import shlex
import subprocess


BASE = Path("hipeac/results/host-b")
DESTINATION = BASE / "20261121-bank-128gib-ddr-gdl-sweep"
CONFIGS = BASE / "20261121-axpy-ddr-gdl-sweep"
ARCH = "PIM_DEVICE_BANK_LEVEL"
CASES = {
    "gemm": ("bank-128gib-gemm-modeled", "PIM Command Stats", "model_completion"),
    "gemv": ("bank-128gib-gemv", "PIM Command Stats", "model_completion"),
    "radix-sort": ("bank-128gib-radix-modeled", "PIM Command Stats", "model_completion"),
    "vec-add": ("bank-128gib-vector-modeled/vec-add", "PIM Command Stats", "model_completion"),
    "prefix-sum": ("bank-128gib-vector-modeled/prefix-sum", "PIM Command Stats", "model_completion"),
    "knn": ("bank-128gib-knn", "KNN was succesfully verified", "verification"),
    "linear-regression": ("bank-128gib-linear-regression-modeled", "PIM Command Stats", "model_completion"),
    "filter-by-key": ("paper-size-filter-pim-modeled/ranks-16", "PIM Command Stats", "model_completion"),
}


def run_case(workload, burst):
    source, marker, outcome = CASES[workload]
    baseline = BASE / f"20261121-{source}" / f"{ARCH}-DDR4_8Gb_x16_3200.command"
    profile = CONFIGS / f"DDR4_BL{burst}.ini"
    directory = DESTINATION / workload
    directory.mkdir(exist_ok=True)
    stem = directory / f"{ARCH}-{profile.stem}"
    command = shlex.split(baseline.read_text())
    command[command.index("-o") + 1] = str(stem.with_suffix(".time"))
    command = [
        f"PIMEVAL_MEM_CONFIG={profile}" if argument.startswith("PIMEVAL_MEM_CONFIG=") else argument
        for argument in command
    ]
    stem.with_suffix(".command").write_text(shlex.join(command) + "\n")
    with stem.with_suffix(".log").open("w") as log:
        status = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    log = stem.with_suffix(".log").read_text()
    bad = re.search(r"wrong answer|incorrect result|pim-error|abort|assertion|not supported|unimplemented", log, re.I)
    result = "pass" if status.returncode == 0 and marker in log and not bad else "fail"
    print(f"{workload} {burst * 16}-bit {result}", flush=True)
    return outcome, (ARCH, str(profile), status.returncode, result)


def main():
    with ThreadPoolExecutor(max_workers=2) as pool:
        for workload in CASES:
            futures = [pool.submit(run_case, workload, burst) for burst in (4, 8, 16, 32, 64)]
            rows = [future.result() for future in futures]
            with (DESTINATION / workload / "status.csv").open("w", newline="") as output:
                writer = csv.writer(output)
                writer.writerow(("architecture", "profile", "exit_code", rows[0][0]))
                writer.writerows(row for _, row in rows)


if __name__ == "__main__":
    main()
