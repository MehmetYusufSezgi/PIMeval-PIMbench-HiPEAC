"""Replay the recorded 128 GiB DDR4 controls with the 512-bit GDDR5 profile."""
import csv
from pathlib import Path
import re
import shlex
import subprocess


RESULTS = Path("hipeac/results/host-b")
DESTINATION = RESULTS / "20261121-bank-128gib-gddr512"
PROFILE = RESULTS / "20261121-axpy-gddr-gdl-sensitivity/GDDR5_8Gb_x32_BL16.ini"
ARCH = "PIM_DEVICE_BANK_LEVEL"
CASES = {
    "axpy": ("paper-scale-axpy-128gib", "scaled_add.int32", "verification"),
    "gemv": ("bank-128gib-gemv", "PIM Command Stats", "model_completion"),
    "gemm": ("bank-128gib-gemm-modeled", "PIM Command Stats", "model_completion"),
    "radix-sort": ("bank-128gib-radix-modeled", "PIM Command Stats", "model_completion"),
    "vec-add": ("bank-128gib-vector-modeled/vec-add", "PIM Command Stats", "model_completion"),
    "prefix-sum": ("bank-128gib-vector-modeled/prefix-sum", "PIM Command Stats", "model_completion"),
    "knn": ("bank-128gib-knn", "KNN was succesfully verified", "verification"),
    "linear-regression": ("bank-128gib-linear-regression-modeled", "PIM Command Stats", "model_completion"),
}


def run_case(workload, source, marker, outcome):
    baseline = RESULTS / f"20261121-{source}" / f"{ARCH}-DDR4_8Gb_x16_3200.command"
    command = shlex.split(baseline.read_text())
    directory = DESTINATION / workload
    directory.mkdir(exist_ok=True)
    stem = directory / f"{ARCH}-{PROFILE.stem}"
    command[command.index("-o") + 1] = str(stem.with_suffix(".time"))
    for index, argument in enumerate(command):
        if argument.startswith("PIMEVAL_MEM_CONFIG="):
            command[index] = f"PIMEVAL_MEM_CONFIG={PROFILE}"
    stem.with_suffix(".command").write_text(shlex.join(command) + "\n")
    with stem.with_suffix(".log").open("w") as log:
        status = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    log = stem.with_suffix(".log").read_text()
    bad = re.search(r"wrong answer|incorrect result|pim-error|abort|assertion|not supported", log, re.I)
    passed = status.returncode == 0 and marker in log and not bad
    with (directory / "status.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("architecture", "profile", "exit_code", outcome))
        writer.writerow((ARCH, str(PROFILE), status.returncode, "pass" if passed else "fail"))
    print(workload, "pass" if passed else "fail", flush=True)


if __name__ == "__main__":
    for case, settings in CASES.items():
        run_case(case, *settings)
