#!/usr/bin/env python3
"""Recheck archived remaining-pilot evidence, retaining expected failed cases."""
import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


def validate(run):
    rows = list(csv.DictReader((run / 'summary.csv').open()))
    report = json.loads((run / 'validation.json').read_text())
    plan = json.loads((run / 'case-plan.json').read_text())
    profiles = {'ddr4': 'DDR', 'lpddr4': 'LPDDR', 'gddr5': 'GDDR', 'hbm2': 'HBM'}
    assert len(rows) == report['expected_cases'] == len(plan) * 16
    assert len({r['case'] for r in rows}) == len(rows)
    assert sum(r['functional_passed'] == 'True' for r in rows) == report['functional_passed']
    assert sum(r['model_screen_passed'] == 'True' for r in rows) == report['model_screen_passed']
    for row in rows:
        text = (run / (row['case'] + '.log')).read_text()
        status = (run / (row['case'] + '.exit-status')).read_text().strip()
        assert status == row['exit_status']
        for marker in ['Simulation Target = ' + row['architecture'],
                       'Memory Protocol: ' + profiles[row['memory']],
                       '#ranks = 1, #banksPerRank = 128, #subarraysPerBank = 32, #rowsPerSubarray = 1024, #colsPerSubarray = 8192',
                       'Number of Threads = 4', 'Load Balanced = 1']:
            assert marker in text, (row['case'], marker)
        totals = re.findall(r'TOTAL -+\s*:\s*(\d+)\s+([-+\deE.]+)\s+([-+\deE.]+)',
                            '\n'.join(text.split('PIM Command Stats:')[1:]))
        assert len(totals) == int(row['statistics_sections'])
        assert sum(int(t[0]) for t in totals) == int(row['pim_command_count'])
        assert abs(sum(float(t[1]) for t in totals) - float(row['pim_command_runtime_ms'])) < 1e-10
        assert abs(sum(float(t[2]) for t in totals) - float(row['pim_command_energy_mj'])) < 1e-8
        if row['functional_passed'] == 'True':
            assert status == '0'
            name = row['case'].split('-', 2)[2]
            case = next(c for c in plan if c['name'] == name)
            assert all(m in text for m in case['markers'])
        else:
            assert row['errors']
        if row['workload'] == 'aes' and 'followup' in run.name:
            assert all(m in text for m in ['CPU_AES_DIFFERS_FROM_OPENSSL',
                       'PIM_AES_MATCHES_UPSTREAM_CPU', 'AES_ENCRYPT_MISMATCH', 'AES_DECRYPT_VERIFIED'])
    for name, digest in json.loads((run / 'fixture-manifest.json').read_text()).items():
        assert hashlib.sha256((run / name).read_bytes()).hexdigest() == digest
    groups = defaultdict(list)
    for row in rows:
        if row['functional_passed'] == 'True' and row['workload'] != 'test-functional':
            groups[(row['architecture'], row['case'].split('-', 2)[2])].append(row)
    checks = []
    for (architecture, case), group in sorted(groups.items()):
        assert len(group) == 4
        assert len({(r['total_copy_bytes'], r['pim_command_count']) for r in group}) == 1
        checks.append(dict(architecture=architecture, case=case,
                           cross_profile_traffic_and_commands_agree=True))
    output = dict(raw_log_checks_passed=True, completed_cases=len(rows),
                  functional_passed=report['functional_passed'],
                  functional_failed=len(rows)-report['functional_passed'],
                  fixture_hashes_match=True, cross_profile_checks=checks,
                  note='Failed benchmark cases are preserved, not reclassified as passes.')
    (run / 'review.json').write_text(json.dumps(output, indent=2) + '\n')
    print(f'{run.name}: {len(rows)} raw cases reviewed; {report["functional_passed"]} verification passes.')


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        validate(Path(arg).resolve())
