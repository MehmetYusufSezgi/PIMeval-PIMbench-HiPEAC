"""Complete the corrected AES study on the tested bit-serial model."""
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import re
import shlex
import subprocess


ROOT = Path("hipeac/results/host-b/20261121-aes-corrected-model")
OUTPUT = ROOT / "full-bitserial-extension"
ARCH = "PIM_DEVICE_BITSIMD_V_AP"
DDR4 = ".hipeac-paper-scale/configs/taco/DDR4_8Gb_x16_3200.ini"
PROFILES = [
    DDR4,
    ".hipeac-paper-scale/configs/lpddr/LPDDR4_8Gb_x16_2400.ini",
    ".hipeac-paper-scale/configs/gddr/GDDR5_8Gb_x32.ini",
    ".hipeac-paper-scale/configs/taco/HBM2_8Gb_x128.ini",
]


def run_case(phase, profile):
    directory = OUTPUT / phase
    directory.mkdir(exist_ok=True)
    stem = directory / f"{ARCH}-{Path(profile).stem}"
    baseline = ROOT / "full-bitserial/encrypt/PIM_DEVICE_BITSIMD_V_AP-DDR4_8Gb_x16_3200.command"
    command = shlex.split(baseline.read_text())
    command[command.index("-o") + 1] = str(stem.with_suffix(".time"))
    command[command.index("timeout") + 1] = "900s"
    command[-2] = phase
    command = [
        f"PIMEVAL_MEM_CONFIG={profile}" if arg.startswith("PIMEVAL_MEM_CONFIG=") else arg
        for arg in command
    ]
    command = ["bash", "-c", 'ulimit -v 1572864; exec "$@"', "_", *command]
    stem.with_suffix(".command").write_text(shlex.join(command) + "\n")
    with stem.with_suffix(".log").open("w") as log:
        status = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    log = stem.with_suffix(".log").read_text()
    bad = re.search(r"pim-error|assertion|not supported|unimplemented|perf energy model not available", log, re.I)
    result = "pass" if status.returncode == 0 and "Completed AES model" in log and not bad else "fail"
    print(phase, Path(profile).stem, result, flush=True)
    return phase, (ARCH, profile, status.returncode, result)


def main():
    cases = [("encrypt", profile) for profile in PROFILES[1:]]
    cases.extend(("decrypt", profile) for profile in PROFILES)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(run_case, *case) for case in cases]
        results = [future.result() for future in futures]
    for phase in ("encrypt", "decrypt"):
        with (OUTPUT / phase / "status.csv").open("w", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(("architecture", "profile", "exit_code", "model_completion"))
            writer.writerows(row for name, row in results if phase == name)


if __name__ == "__main__":
    main()
