"""Run the corrected AES horizontal paper-size models with bounded concurrency."""
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import re
import shlex
import subprocess


ROOT = Path("hipeac/results/host-b/20261122-corrected-aes-horizontal/allocator-check/parallel-retry")
SNAPSHOT = Path(".hipeac-paper-scale")
PROFILES = (
    "taco/DDR4_8Gb_x16_3200.ini",
    "lpddr/LPDDR4_8Gb_x16_2400.ini",
    "gddr/GDDR5_8Gb_x32.ini",
    "taco/HBM2_8Gb_x128.ini",
)
ARCHITECTURES = ("PIM_DEVICE_BANK_LEVEL", "PIM_DEVICE_FULCRUM")


def run_case(phase, arch, profile):
    output = ROOT / "matrix" / phase
    output.mkdir(exist_ok=True, parents=True)
    stem = output / f"{arch}-{Path(profile).stem}"
    command = [
        "bash", "-c", 'ulimit -c 0; ulimit -v 4194304; exec "$@"', "_",
        "/usr/bin/time", "-v", "-o", str(stem.with_suffix(".time")), "timeout", "5400s",
        "env", "-i", "PATH=/usr/bin:/bin", "LC_ALL=C", "PIMEVAL_ANALYSIS_MODE=1",
        f"PIMEVAL_SIM_TARGET={arch}", "PIMEVAL_NUM_RANKS=10", "PIMEVAL_MAX_NUM_THREADS=4",
        "PIMEVAL_NUM_BANK_PER_RANK=128", "PIMEVAL_NUM_SUBARRAY_PER_BANK=16",
        "PIMEVAL_NUM_ROW_PER_SUBARRAY=4096", "PIMEVAL_NUM_COL_PER_SUBARRAY=8192",
        f"PIMEVAL_MEM_CONFIG={SNAPSHOT / 'configs' / profile}", "stdbuf", "-oL",
        str(ROOT.parent / "model.out"), phase, "67108865",
    ]
    stem.with_suffix(".command").write_text(shlex.join(command) + "\n")
    with stem.with_suffix(".log").open("w") as log:
        status = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=False)
    log = stem.with_suffix(".log").read_text()
    invalid = re.search(
        r"pim-error|assertion|not supported|unimplemented|perf energy model not available", log, re.I
    )
    outcome = "pass" if status.returncode == 0 and "Completed AES model" in log and not invalid else "fail"
    return phase, arch, profile, status.returncode, outcome


def main():
    original = ROOT.parent / "paper-scale-matrix"
    with (ROOT.parent / "memory-retry/status.csv").open(newline="") as solved:
        complete = {(r["phase"], r["architecture"], r["profile"]) for r in csv.DictReader(solved)
                    if r["model_completion"] == "pass"}
    with (original / "status.csv").open(newline="") as attempts:
        jobs = []
        for row in csv.DictReader(attempts):
            if row["model_completion"] == "pass":
                continue
            phase, arch, profile = (row[key] for key in ("phase", "architecture", "profile"))
            if (phase, arch, profile) in complete:
                continue
            log = original / "matrix" / phase / f"{arch}-{Path(profile).stem}.log"
            if "std::bad_alloc" in log.read_text():
                jobs.append((phase, arch, profile))
    with (ROOT / "status.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(("phase", "architecture", "profile", "exit_code", "model_completion"))
        output.flush()
        with ThreadPoolExecutor(max_workers=4) as pool:
            from concurrent.futures import as_completed
            for future in as_completed(pool.submit(run_case, *job) for job in jobs):
                row = future.result()
                writer.writerow(row)
                output.flush()
                print(*row, flush=True)


if __name__ == "__main__":
    main()
