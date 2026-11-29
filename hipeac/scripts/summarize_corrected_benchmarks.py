#!/usr/bin/env python3
"""Summarize corrected benchmark runs from the preserved per-case ledgers."""

import csv
from pathlib import Path
import re


RESULTS = Path(__file__).resolve().parents[1] / "results" / "host-b"
ML = Path("20261122-corrected-ml")
AES = Path("20261121-aes-corrected-model")
CACHED = Path("20261122-corrected-aes-horizontal/allocator-check")
FIELDS = (
    "workload", "phase", "ranks", "architecture", "profile", "size", "basis",
    "outcome", "exit_code", "bytes_transferred", "modeled_copy_ms", "commands",
    "modeled_command_ms", "modeled_command_mj", "wall_time", "peak_rss_kib", "log",
)


def stat_values(log, timing):
    copies, _, commands = log.partition("PIM Command Stats:")
    copy = re.search(r"TOTAL -+ :\s+(\d+) bytes\s+(\S+) ms Estimated Runtime", copies)
    command = re.search(r"TOTAL -+ :\s+(\d+)\s+(\S+)\s+(\S+)", commands)
    wall = re.search(r"Elapsed \(wall clock\) time .*?: (\S+)", timing)
    memory = re.search(r"Maximum resident set size \(kbytes\): (\d+)", timing)
    return (*(copy.groups() if copy else ("", "")),
            *(command.groups() if command else ("", "", "")),
            wall[1] if wall else "", memory[1] if memory else "")


def rows(capture, workload, ranks, basis, phase="", size="", nested_phase=False):
    directory = RESULTS / capture
    ledger = directory / "status.csv"
    if not ledger.exists():
        return
    with ledger.open(newline="") as source:
        for case in csv.DictReader(source):
            arch, profile = case["architecture"], case["profile"]
            operation = case.get("phase", phase)
            stem = f"{arch}-{Path(profile).stem}"
            log_directory = directory
            if workload == "Random forest":
                stem = f"rf-{stem}"
            if "km-typed-full-functional" in capture.parts:
                stem = Path(profile).stem
            if nested_phase:
                log_directory = directory / "matrix" / operation
            log_path = log_directory / f"{stem}.log"
            log = log_path.read_text()
            timing = (log_directory / f"{stem}.time").read_text()
            outcome = case.get("verification") or case["model_completion"]
            stats = stat_values(log, timing)
            if outcome == "pass" and any(item == "" for item in stats):
                raise ValueError(f"Incomplete statistics in {log_path}")
            yield (
                workload, operation, ranks, arch, profile,
                size or case.get("size") or case.get("points"), basis, outcome, case["exit_code"],
                *stats, log_path.relative_to(RESULTS),
            )


def main():
    captures = (
        (ML / "rf-path-check", "Random forest", 10, "functional, every path and vote"),
        (ML / "rf-128gib", "Random forest", 16, "functional, every path and vote"),
        (ML / "km-typed-model", "K-means", 10, "modeled, typed membership mask"),
        (ML / "km-typed-model/ranks-16", "K-means", 16, "modeled, typed membership mask"),
        (ML / "km-typed-full-functional", "K-means", 10, "functional, typed membership mask"),
        (AES / "full-bitserial/encrypt", "AES-256", 10, "modeled, corrected odd-round keys",
         "encrypt", "1073741824"),
        (AES / "full-bitserial-extension/encrypt", "AES-256", 10,
         "modeled, corrected odd-round keys", "encrypt", "1073741824"),
        (AES / "full-bitserial-extension/decrypt", "AES-256", 10,
         "modeled, corrected odd-round keys", "decrypt", "1073741824"),
        (CACHED / "paper-probe", "AES-256", 10,
         "modeled, corrected odd-round keys and allocation cache", "", "1073741824", True),
        (CACHED / "paper-scale-matrix", "AES-256", 10,
         "modeled, corrected odd-round keys and allocation cache", "", "1073741824", True),
        (CACHED / "memory-retry", "AES-256", 10,
         "modeled, corrected odd-round keys and allocation cache", "", "1073741824", True),
        (CACHED / "parallel-retry", "AES-256", 10,
         "modeled, corrected odd-round keys and allocation cache", "", "1073741824", True),
        (CACHED / "ranks-16", "AES-256", 16,
         "modeled, corrected odd-round keys and allocation cache", "", "1073741824", True),
    )
    results = {}
    for capture in captures:
        for row in rows(*capture):
            key = row[:7]
            if key not in results or row[7] == "pass":
                results[key] = row
    with (RESULTS / "corrected-benchmark-comparison-2026-11-22.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(FIELDS)
        writer.writerows(results.values())


if __name__ == "__main__":
    main()
