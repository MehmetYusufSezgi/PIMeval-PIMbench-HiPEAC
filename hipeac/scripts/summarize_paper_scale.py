#!/usr/bin/env python3
"""Extract metrics from the November 21 paper-scale experiment captures."""

import argparse
import csv
import re
from pathlib import Path


METRICS = (
    "wall_time", "peak_rss_kib", "bytes_transferred", "modeled_copy_ms",
    "command_count", "modeled_command_ms", "modeled_command_mj",
    "reported_host_ms", "reported_host_prefix_ms",
)


def parse_case(directory, case):
    stem = f"{case['architecture']}-{Path(case['profile']).stem}"
    log = (directory / f"{stem}.log").read_text()
    timing = (directory / f"{stem}.time").read_text()
    copy_stats, _, command_stats = log.partition("PIM Command Stats:")
    copy = re.search(r"TOTAL -+ :\s+(\d+) bytes\s+(\S+) ms Estimated Runtime", copy_stats)
    command = re.search(r"TOTAL -+ :\s+(\d+)\s+(\S+)\s+(\S+)", command_stats)
    wall = re.search(r"Elapsed \(wall clock\) time .*?: (\S+)", timing)
    memory = re.search(r"Maximum resident set size \(kbytes\): (\d+)", timing)
    host = re.search(r"^Host elapsed time:\s+([\d.]+?)\s+ms", log, re.MULTILINE)
    prefix = re.search(r"^Host elapsed time for Prefix Sum:\s+([\d.]+?)\s+ms", log, re.MULTILINE)
    result = case.get("verification") or case.get("model_completion")
    if result == "pass" and not all((copy, command, wall, memory)):
        raise ValueError(f"{directory}/{stem}: incomplete statistics on passing case")
    values = (
        *(wall.groups() if wall else ("",)),
        *(memory.groups() if memory else ("",)),
        *(copy.groups() if copy else ("", "")),
        *(command.groups() if command else ("", "", "")),
        *(host.groups() if host else ("",)),
        *(prefix.groups() if prefix else ("",)),
    )
    return dict(case, **dict(zip(METRICS, values)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", type=Path, nargs="+")
    args = parser.parse_args()
    for directory in args.captures:
        with (directory / "status.csv").open(newline="") as source:
            reader = csv.DictReader(source)
            columns = (*reader.fieldnames, *METRICS)
            rows = [parse_case(directory, case) for case in reader]
        with (directory / "summary.csv").open("w", newline="") as destination:
            writer = csv.DictWriter(destination, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        print(f"{directory}: {len(rows)} cases")


if __name__ == "__main__":
    main()
