#!/usr/bin/env python3
"""Collect the current compiled parameters and a controlled clock-scaling probe.

Python 3.8+, standard library only. Run from the original private checkout after
the completed clean rebuild. No simulator source or production INI is changed.
Exit 0 means collection completed, not that the energy model is calibrated.
"""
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


def collect():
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
    return 0


if __name__ == "__main__":
    try:
        sys.exit(collect())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print("ERROR: " + str(error), file=sys.stderr)
        sys.exit(1)
