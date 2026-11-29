#!/usr/bin/env python3
"""Summarize completed overnight benchmark checks without modifying their raw captures."""

import csv
from pathlib import Path
import re


RESULTS = Path(__file__).resolve().parents[1] / "results" / "host-b"
CAPTURES = (
    "filter-host-gather",
    "prefix-functional",
    "prefix-bitserial-functional",
    "vector-add-chunked-functional",
    "filter-chunked-end-to-end",
    "radix-functional-ddr4",
)
FIELDS = (
    "capture", "elements", "architecture", "profile", "exit_code", "verification",
    "wall_time", "peak_rss_kib", "log", "command",
)


def row_for(directory, capture, result):
    size = result.get("pairs") or result.get("elements")
    arch = result.get("architecture", "")
    profile = result.get("profile", "")
    if not size:
        size = "134217728"
    if arch:
        stem = f"{arch}-{Path(profile).stem}"
        if capture != "radix-functional-ddr4":
            stem = f"{size}-{stem}"
    else:
        stem = size
    filename = directory / stem
    timing = filename.with_suffix(".time").read_text()
    wall = re.search(r"Elapsed \(wall clock\) time .*?: (\S+)", timing)
    rss = re.search(r"Maximum resident set size \(kbytes\): (\d+)", timing)
    verification = result.get("verification") or ("pass" if result["exit_code"] == "0" else "fail")
    return dict(
        capture=capture, elements=size, architecture=arch, profile=profile,
        exit_code=result["exit_code"], verification=verification,
        wall_time=wall[1] if wall else "", peak_rss_kib=rss[1] if rss else "",
        log=filename.with_suffix(".log").relative_to(RESULTS),
        command=filename.with_suffix(".command").relative_to(RESULTS),
    )


def main():
    destination = RESULTS / "overnight-functional-checks-2026-11-21.csv"
    with destination.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS)
        writer.writeheader()
        for capture in CAPTURES:
            directory = RESULTS / f"20261121-{capture}"
            ledger = directory / "status.csv"
            if not ledger.exists():
                continue
            with ledger.open(newline="") as source:
                writer.writerows(row_for(directory, capture, row) for row in csv.DictReader(source))


if __name__ == "__main__":
    main()
