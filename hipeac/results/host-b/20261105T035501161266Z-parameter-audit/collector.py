#!/usr/bin/env python3
"""Collect the current compiled parameters and a controlled clock-scaling probe.

Python 3.8+, standard library only. Run from the original private checkout after
the completed clean rebuild. No simulator source or production INI is changed.
Exit 0 means collection completed, not that the energy model is calibrated.
With --compare-to, success also requires the clock-unit parameter regression.
"""
import argparse
import configparser
import csv
import hashlib
import io
import json
import math
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = next(parent for parent in Path(__file__).resolve().parents
            if (parent / "libpimeval").is_dir() and (parent / "PIMbench").is_dir())
ORIGINAL = "19ae831ccb522af8e66cad73677655d6e676d764"
PROFILES = {
    "ddr4": "configs/taco/DDR4_8Gb_x16_3200.ini",
    "lpddr4": "configs/lpddr/LPDDR4_8Gb_x16_2400.ini",
    "gddr5": "configs/gddr/GDDR5_8Gb_x32.ini",
    "hbm2": "configs/hbm/HBM2_8Gb_x128.ini",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ratio(changed, original):
    before, after = float(original), float(changed)
    if not math.isfinite(before) or not math.isfinite(after):
        raise ValueError("nonfinite getter output")
    return after / before if before else None


def compare_clock_units(run, reference):
    """Check the new clock conversion against an audit made before that change."""
    def read_rows(directory):
        with (directory / "parameters.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        keyed = {(row["memory"], int(row["clock_factor"])): row for row in rows}
        expected = {(memory, factor) for memory in PROFILES for factor in (1, 2)}
        if len(rows) != 8 or set(keyed) != expected:
            raise ValueError("comparison needs eight unique parameter rows: " + str(directory))
        return keyed

    def near(left, right):
        if left is None or right is None:
            return False
        return math.isclose(float(left), float(right), rel_tol=1e-6, abs_tol=1e-9)

    before, after = read_rows(reference), read_rows(run)
    same_configs = (json.loads((reference / "ini-values.json").read_text()) ==
                    json.loads((run / "ini-values.json").read_text()))
    controls = ("tck_ns", "row_read_ns", "row_activate_ns", "row_precharge_ns",
                "tccd_s_ns", "tccd_l_ns", "device_width_bits", "burst_length",
                "derived_gdl_bits", "chips_per_rank", "rank_bw_label_gbps",
                "read_raw", "write_raw", "logic_raw", "active_background_mw")
    phases = ("activate_raw", "precharge_raw", "actpre_raw")
    checks = []
    for (memory, factor), old in before.items():
        new = after[memory, factor]
        checks.append(dict(
            memory=memory, clock_factor=factor,
            controls_unchanged=all(near(new[key], old[key]) for key in controls),
            phase_energy_matches_old_times_tck=all(
                near(new[key], float(old[key]) * float(old["tck_ns"])) for key in phases),
            nonnegative_finite_phases=all(
                math.isfinite(float(new[key])) and float(new[key]) >= 0 for key in phases),
            activation_plus_precharge_consistent=near(
                float(new["activate_raw"]) + float(new["precharge_raw"]), new["actpre_raw"])))
    clock_checks = {}
    for memory in PROFILES:
        original, doubled = after[memory, 1], after[memory, 2]
        clock_checks[memory] = all(near(ratio(doubled[key], original[key]), 2)
                                   for key in ("tck_ns", "row_read_ns", "read_raw",
                                               "write_raw", *phases))
    passed = (same_configs and all(clock_checks.values()) and all(
        all(row[key] for key in ("controls_unchanged", "phase_energy_matches_old_times_tck",
                                "nonnegative_finite_phases", "activation_plus_precharge_consistent"))
        for row in checks))
    report = dict(reference_directory=str(reference), identical_original_ini_fields=same_configs,
                  checked_rows=len(checks), row_checks=checks,
                  all_phase_energies_scale_with_clock=clock_checks, passed=passed,
                  scope="Parameter-unit regression; workloads and physical calibration are separate")
    (run / "clock-unit-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Clock-unit comparison: " + ("PASS" if passed else "FAIL")
          + " (8 parameter rows; see clock-unit-validation.json)", flush=True)
    return passed


def collect(compare_to=None):
    if compare_to is not None:
        compare_to = (ROOT / compare_to).resolve()
        if not (compare_to / "parameters.csv").is_file():
            raise ValueError("reference audit parameters.csv not found: " + str(compare_to))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run = ROOT / "hipeac/results/host-b" / (stamp + "-parameter-audit")
    run.mkdir(parents=True, exist_ok=False)
    print("Saving audit to " + str(run.relative_to(ROOT)), flush=True)
    (run / "commit.txt").write_text(git("rev-parse", "HEAD"))
    (run / "working-tree.txt").write_text(git("status", "--short"))
    (run / "source-vs-pinned.patch").write_text(git("diff", ORIGINAL, "--", "libpimeval/src"))
    (run / "environment.json").write_text(json.dumps(dict(
        host=platform.node(), platform=platform.platform(), python=sys.version), indent=2) + "\n")
    shutil.copyfile(__file__, run / "collector.py")
    source = ROOT / "hipeac/diagnostics/inspect_memory_parameters.cpp"
    shutil.copyfile(source, run / "probe.cpp")
    paths, labels, configs, fingerprints = [], [], {}, {}
    tracked = git("ls-files", "libpimeval/src").splitlines()
    for path in tracked + ["libpimeval/lib/libpimeval.a", str(source.relative_to(ROOT))]:
        fingerprints[path] = sha256(ROOT / path)
    for memory, config in PROFILES.items():
        path = ROOT / config
        original_text = path.read_text()
        parser = configparser.ConfigParser(inline_comment_prefixes=(";",))
        parser.optionxform = str
        parser.read_string(original_text)
        configs[memory] = {section: dict(parser[section]) for section in parser.sections()}
        fingerprints[config] = sha256(path)
        tck = float(parser["timing"]["tCK"])
        if not math.isfinite(tck) or tck <= 0:
            raise ValueError("invalid tCK in " + config)
        doubled, count = re.subn(
            r"(?m)^(\s*tCK\s*=\s*)[^;\r\n]+",
            lambda match: match.group(1) + format(tck * 2, ".12g"), original_text)
        if count != 1:
            raise ValueError("expected exactly one tCK entry in " + config)
        for factor, text in ((1, original_text), (2, doubled)):
            snapshot = run / (memory + ("" if factor == 1 else "-tck2") + ".ini")
            snapshot.write_text(text)
            paths.append(snapshot)
            labels.append((memory, factor))
    (run / "input-sha256.json").write_text(json.dumps(fingerprints, indent=2) + "\n")
    (run / "ini-values.json").write_text(json.dumps(configs, indent=2) + "\n")

    binary = run / "probe.out"
    commands = [
        ("compile", ["g++", "-std=c++17", "-O2", "-Ilibpimeval/src", str(source),
                     "-Llibpimeval/lib", "-lpimeval", "-o", str(binary)]),
        ("probe", [str(binary), *map(str, paths)]),
    ]
    for name, command in commands:
        (run / (name + ".command.json")).write_text(json.dumps(command, indent=2) + "\n")
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        (run / (name + ".stdout.txt")).write_text(result.stdout)
        (run / (name + ".stderr.txt")).write_text(result.stderr)
        (run / (name + ".exit-status")).write_text(str(result.returncode) + "\n")
        if result.returncode:
            raise ValueError(name + " failed; see " + str(run))
    rows = list(csv.DictReader(io.StringIO(result.stdout)))
    if len(rows) != 8:
        raise ValueError("expected 8 parameter rows")
    for row, (memory, factor), path in zip(rows, labels, paths):
        if row["profile"] != str(path):
            raise ValueError("unexpected probe row order")
        row.update(memory=memory, clock_factor=factor)
    with (run / "parameters.csv").open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    observations = {}
    for i, memory in enumerate(PROFILES):
        original, changed = rows[2 * i:2 * i + 2]
        observations[memory] = {key + "_ratio": ratio(changed[key], original[key])
                               for key in ("tck_ns", "row_read_ns", "activate_raw",
                                           "precharge_raw", "actpre_raw", "read_raw", "write_raw")}
        item = observations[memory]
        print("{0}: GDL={1} bits, BW label={2} GB/s; tCK x2 gives row-read x{3:.6g}, "
              "combined ACT/PRE x{4:.6g}".format(
                  memory, original["derived_gdl_bits"], original["rank_bw_label_gbps"],
                  item["row_read_ns_ratio"], item["actpre_raw_ratio"]), flush=True)
    (run / "clock-scaling.json").write_text(json.dumps(observations, indent=2) + "\n")
    (run / "README.md").write_text(
        "# Compiled memory-parameter audit\n\n"
        "Collection completed for four original profiles and four temporary copies "
        "with tCK doubled while all cycle/current parameters were held constant. "
        "Production INIs and model source were not modified.\n\n"
        "parameters.csv records compiled getters; ini-values.json records INI fields. "
        "Energy fields ending in _raw retain the original getter convention. They "
        "are not certified physical pJ. clock-scaling.json records observed ratios, "
        "not a pass/fail verdict about model calibration.\n\n"
        "The compiled probe, source hashes, actual revision, source diff against the "
        "pinned baseline, configurations and commands establish provenance. This "
        "collector does not run workloads or change the existing regression records.\n")
    print("Audit captured. Energy units/provenance still require review.\nResults: "
          + str(run.relative_to(ROOT)), flush=True)
    if compare_to is not None:
        return 0 if compare_clock_units(run, compare_to) else 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-to", type=Path,
                        help="audit directory captured before adding the tCK energy conversion")
    arguments = parser.parse_args()
    try:
        sys.exit(collect(arguments.compare_to))
    except (OSError, ValueError, KeyError, csv.Error, subprocess.CalledProcessError) as error:
        print("ERROR: " + str(error), file=sys.stderr)
        sys.exit(1)
