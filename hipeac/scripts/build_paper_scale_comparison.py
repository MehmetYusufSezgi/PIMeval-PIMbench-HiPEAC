#!/usr/bin/env python3
"""Collect the main matched-geometry study cases into one comparison CSV."""

import csv
from decimal import Decimal
from pathlib import Path
import re


RESULTS = Path(__file__).resolve().parents[1] / "results" / "host-b"
CAPTURES = {
    "AXPY": ("functional", "Published element count", (
        "paper-scale-axpy",)),
    "GEMV": ("analysis", "1024 independent copies and invocations", (
        "paper-size-gemv-modeled",)),
    "GEMM": ("analysis", "Stock per-column command trace", (
        "paper-scale-gemm-modeled-ddr4", "paper-scale-gemm-modeled-extension")),
    "Radix sort": ("analysis with host check", "Host supplies bucket counts", (
        "paper-scale-radix-modeled",)),
    "Vector add": ("analysis", "Simulator data backing omitted in analysis mode", (
        "vector-model-storage-retry/full-scale/vec-add",)),
    "Prefix sum": ("analysis", "Simulator data backing omitted in analysis mode", (
        "vector-model-storage-retry/full-scale/prefix-sum",)),
    "Filter by key": ("analysis", "PIM compare and bitmap copy only", (
        "paper-size-filter-pim-modeled/ranks-10",)),
    "k-NN": ("functional", "20 test points and k=5, from stock defaults", (
        "paper-size-knn",)),
    "Linear regression": ("functional with wide reference", "Stock inputs use identical X and Y", (
        "linear-regression-12-thread-retry", "paper-size-linear-regression-extension")),
}
BANK_CAPTURES = {
    "AXPY": ("functional", "Published element count", ("paper-scale-axpy-128gib",)),
    "GEMV": ("analysis", "1024 independent copies and invocations", ("bank-128gib-gemv",)),
    "GEMM": ("analysis", "Stock PIM trace with invariant host storage", ("bank-128gib-gemm-modeled",)),
    "Radix sort": ("analysis", "Stock PIM trace; host reshuffle omitted", ("bank-128gib-radix-modeled",)),
    "Vector add": ("analysis", "Simulator data backing omitted in analysis mode", (
        "bank-128gib-vector-modeled/vec-add",)),
    "Prefix sum": ("analysis", "Simulator data backing omitted in analysis mode", (
        "bank-128gib-vector-modeled/prefix-sum",)),
    "Filter by key": ("analysis", "PIM compare and bitmap copy only", (
        "paper-size-filter-pim-modeled/ranks-16",)),
    "k-NN": ("functional", "20 test points and k=5, from stock defaults", ("bank-128gib-knn",)),
    "Linear regression": ("analysis", "Stock PIM trace; fitting omitted", (
        "bank-128gib-linear-regression-modeled",)),
}
FIELDS = (
    "workload", "ranks", "capacity_gib", "architecture", "profile", "basis", "qualification",
    "exit_code", "outcome",
    "bytes_transferred", "modeled_copy_ms", "command_count", "modeled_command_ms",
    "modeled_command_mj", "reported_host_ms", "reported_host_prefix_ms", "wall_time",
    "peak_rss_kib", "command_time_over_ddr4", "command_energy_over_ddr4", "source",
)


def read_capture(name):
    path = RESULTS / f"20261121-{name}" / "summary.csv"
    if not path.exists():
        return []
    with path.open(newline="") as stream:
        return [dict(row, source=str(path.relative_to(RESULTS))) for row in csv.DictReader(stream)]


def compare(rows, field):
    baseline = {
        row["architecture"]: Decimal(row[field])
        for row in rows
        if Path(row["profile"]).stem == "DDR4_8Gb_x16_3200" and row[field]
    }
    return [
        str(round(Decimal(row[field]) / baseline[row["architecture"]], 6))
        if row[field] and baseline.get(row["architecture"]) else ""
        for row in rows
    ]


def write_cases(writer, captures_by_workload, ranks):
    for workload, (basis, qualification, captures) in captures_by_workload.items():
        rows = [row for name in captures for row in read_capture(name)]
        command_ratios = compare(rows, "modeled_command_ms")
        energy_ratios = compare(rows, "modeled_command_mj")
        for row, command_ratio, energy_ratio in zip(rows, command_ratios, energy_ratios):
            row.update(
                workload=workload,
                ranks=ranks,
                capacity_gib=ranks * 8,
                basis=basis,
                qualification=qualification,
                outcome=row.get("verification") or row.get("model_completion"),
                command_time_over_ddr4=command_ratio,
                command_energy_over_ddr4=energy_ratio,
            )
            writer.writerow({field: row.get(field, "") for field in FIELDS})


def write_gdl_sweep():
    captures = {"axpy": "axpy-ddr-gdl-sweep"}
    sweep = RESULTS / "20261121-bank-128gib-ddr-gdl-sweep"
    if sweep.exists():
        captures.update({
            path.parent.name: f"bank-128gib-ddr-gdl-sweep/{path.parent.name}"
            for path in sweep.glob("*/summary.csv")
        })
    fields = (
        "workload", "gdl_bits", "modeled_command_ms", "modeled_command_mj",
        "command_time_over_128_bit", "bytes_transferred", "command_count", "source",
    )
    destination = RESULTS / "paper-scale-gdl-sweep-2026-11-21.csv"
    with destination.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for workload, capture in sorted(captures.items()):
            cases = {
                16 * int(re.search(r"BL(\d+)", Path(row["profile"]).stem)[1]): row
                for row in read_capture(capture)
            }
            if set(cases) != {64, 128, 256, 512, 1024}:
                raise ValueError(f"{workload}: incomplete GDL sweep")
            baseline = Decimal(cases[128]["modeled_command_ms"])
            for width, row in sorted(cases.items()):
                if row["exit_code"] != "0":
                    raise ValueError(f"{workload}: failed {width}-bit GDL case")
                writer.writerow(dict(
                    workload=workload,
                    gdl_bits=width,
                    modeled_command_ms=row["modeled_command_ms"],
                    modeled_command_mj=row["modeled_command_mj"],
                    command_time_over_128_bit=round(Decimal(row["modeled_command_ms"]) / baseline, 6),
                    bytes_transferred=row["bytes_transferred"],
                    command_count=row["command_count"],
                    source=row["source"],
                ))


def main():
    destination = RESULTS / "paper-scale-comparison-2026-11-21.csv"
    with destination.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        write_cases(writer, CAPTURES, 10)
        write_cases(writer, BANK_CAPTURES, 16)
    write_gdl_sweep()


if __name__ == "__main__":
    main()
