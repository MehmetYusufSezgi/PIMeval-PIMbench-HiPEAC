#!/usr/bin/env python3
"""Archive a bounded cross-architecture/profile compatibility experiment."""
import argparse
import csv
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import run_energy_regression as base

ROOT = base.ROOT
TARGETS = ['PIM_DEVICE_BITSIMD_V', 'PIM_DEVICE_BITSIMD_V_AP',
           'PIM_DEVICE_FULCRUM', 'PIM_DEVICE_BANK_LEVEL']
CASES = {
    'axpy': ['-l', '1024'],
    'gemv': ['-r', '64', '-d', '32'],
    'gemm': ['-r', '32', '-d', '16', '-z', '8'],
    'vec-add': ['-l', '1024'],
    'prefix-sum': ['-l', '1024'],
    'radix-sort': ['-n', '1024'],
}

APPLICATIONS = {
    'relu': ['-r','8','-c','8','-d','2'],
    'pooling': ['-r','8','-c','8','-d','2','-l','2','-w','2','-s','2'],
    'convolution': ['-r','8','-c','8','-d','2','-z','2','-l','3','-w','3'],
    'linear-regression': ['-l','1024'],
    'knn': ['-n','64','-m','4','-d','2','-k','3'],
    'hdc': ['-R','16','-Q','4','-d','1024','-k','3'],
}
EXECUTABLES = {'pooling':'pool', 'convolution':'conv', 'linear-regression':'lr'}
SUCCESS = {'gemv':['Correct Answer!!'], 'gemm':['Starting verification......'],
           'radix-sort':['All correct!'], 'relu':['Success: PIM results match with CPU'],
           'pooling':['Success: PIM results match with CPU'],
           'convolution':['Success: PIM results match with CPU'],
           'linear-regression':['Correct Answer!'],
           'knn':['KNN was succesfully verified against host result'],
           'hdc':['[INFO] CPU and PIM results match.']}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=['initial','applications'], default='initial')
    args = parser.parse_args()
    cases = CASES if args.suite == 'initial' else APPLICATIONS
    run = ROOT / 'hipeac/results/host-b' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '-' + args.suite + '-architecture-sweep')
    run.mkdir(parents=True)
    print('Saving results to ' + str(run.relative_to(ROOT)), flush=True)
    def save(name, obj):
        (run / name).write_text(json.dumps(obj, indent=2) + '\n')
    (run / 'commit.txt').write_text(base.git('rev-parse', 'HEAD'))
    (run / 'working-tree.txt').write_text(base.git('status', '--short'))
    (run / 'source-changes.patch').write_text(base.git('diff', 'HEAD'))
    shutil.copyfile(__file__, run / Path(__file__).name)
    shutil.copyfile(Path(base.__file__), run / 'run_energy_regression.py')
    env = {k:v for k,v in os.environ.items() if not k.startswith('PIMEVAL_')}
    env['LC_ALL'] = 'C'
    save('environment.json', dict(host=platform.node(), platform=platform.platform(), python=sys.version,
         timeout_seconds=120, common_geometry=base.COMMON, load_balance=1,
         suite=args.suite, input_policy='Unmodified upstream input generators; initial suite uses deterministic i % 1024 vectors. See archived source hashes for application generators.',
         scope='Small compatibility/functional pilot; common logical geometry, not matched physical hardware or architectural resources.',
         wall_time_scope='launcher, simulator, host work and verification'))
    builds = []
    commands = [['make', '-C', 'libpimeval', 'clean'], ['make', '-C', 'libpimeval', '-j4']]
    commands += [['make', '-C', f'PIMbench/{k}/PIM', '-B', '-j2'] for k in cases]
    for i, cmd in enumerate(commands):
        with (run / f'build-{i:02d}.log').open('w') as out:
            result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
        builds.append(dict(command=cmd, exit_status=result.returncode))
        save('builds.json', builds)
        if result.returncode:
            raise RuntimeError('Build failed: ' + shlex.join(cmd))
    sources = base.git('ls-files', 'libpimeval', 'PIMbench', 'util', 'app_launcher.py', 'Makefile.common').splitlines()
    inputs = [p for p in sources if (ROOT / p).is_file()]
    inputs += ['libpimeval/lib/libpimeval.a'] + [f'PIMbench/{k}/PIM/{EXECUTABLES.get(k,k)}.out' for k in cases]
    for memory, (_, profile) in base.PROFILES.items():
        shutil.copyfile(ROOT / profile, run / (memory + '.ini'))
        inputs.append(profile)
    save('input-sha256.json', {p:base.sha256(ROOT / p) for p in sorted(set(inputs))})
    rows = []
    for target_id, target in enumerate(TARGETS):
        for memory, (protocol, profile) in base.PROFILES.items():
            for kernel, args in cases.items():
                label = f'{target_id}-{memory}-{kernel}'
                cmd = [sys.executable, 'app_launcher.py', str(target_id), f'PIMbench/{kernel}/PIM/{EXECUTABLES.get(kernel,kernel)}.out',
                       '--mem-config', profile, *base.COMMON, '--load-balance', '1', *args, '-v', 't']
                (run / (label + '.command.txt')).write_text(shlex.join(cmd) + '\n')
                row = dict(case=label, architecture=target, memory=memory, workload=kernel)
                start = time.perf_counter()
                try:
                    with (run / (label + '.log')).open('w') as out:
                        result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT, timeout=120)
                    row['exit_status'] = result.returncode
                except subprocess.TimeoutExpired:
                    row['exit_status'] = 'timeout'
                row['simulator_wall_seconds'] = time.perf_counter() - start
                (run / (label + '.exit-status')).write_text(str(row['exit_status']) + '\n')
                log = (run / (label + '.log')).read_text(errors='replace')
                errors = [m.group(0) for m in base.ERROR.finditer(log)]
                errors += re.findall(r'Failure:.*|Mismatch between.*|KNN verification failed.*', log)
                warnings = [line.strip() for line in log.splitlines() if 'PIM-Warning' in line or 'unsupported' in line.lower() or 'not available' in line.lower()]
                markers = ['Memory Protocol: ' + protocol,
                           'Current Device = PIM_FUNCTIONAL, Simulation Target = ' + target,
                           '#ranks = 1, #banksPerRank = 128, #subarraysPerBank = 32, #rowsPerSubarray = 1024, #colsPerSubarray = 8192',
                           'Number of Threads = 4', 'Load Balanced = 1', 'PIM Command Stats:']
                markers += SUCCESS.get(kernel, [])
                missing = [m for m in markers if m not in log]
                row['functional_passed'] = row['exit_status'] == 0 and not errors and not missing
                row['verification_evidence'] = 'explicit success marker' if kernel in SUCCESS and kernel != 'gemm' else 'verification enabled; absence of mismatch (upstream verifier limitation)'
                row['model_warnings'] = '\n'.join(dict.fromkeys(warnings))
                row['errors'] = '; '.join(errors + ['missing: ' + m for m in missing])
                copy = re.search(r'TOTAL -+\s*:\s*(\d+) bytes\s+' + base.NUMBER + r' ms Estimated Runtime\s+' + base.NUMBER + r' mj Estimated Energy', log)
                commands = re.search(r'TOTAL -+\s*:\s*(\d+)\s+' + base.NUMBER + r'\s+' + base.NUMBER, log.split('PIM Command Stats:',1)[-1])
                for key in ('total_copy_bytes','copy_runtime_ms','reported_copy_energy_mj_diagnostic','pim_command_count','pim_command_runtime_ms','pim_command_energy_mj'):
                    row[key] = ''
                if copy:
                    row.update(zip(('total_copy_bytes','copy_runtime_ms','reported_copy_energy_mj_diagnostic'),copy.groups()))
                if commands:
                    row.update(zip(('pim_command_count','pim_command_runtime_ms','pim_command_energy_mj'),commands.groups()))
                row['modeled_metrics_usable'] = bool(row['functional_passed'] and copy and commands and not warnings and float(row['pim_command_runtime_ms']) > 0 and float(row['pim_command_energy_mj']) >= 0)
                rows.append(row)
                save('validation.json', dict(expected_cases=len(TARGETS)*len(base.PROFILES)*len(cases), completed_cases=len(rows), functional_passed=sum(r['functional_passed'] for r in rows), modeled_metrics_usable=sum(r['modeled_metrics_usable'] for r in rows), cases=rows))
                with (run / 'summary.csv').open('w', newline='') as out:
                    writer=csv.DictWriter(out,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
                print(f"{'PASS' if row['functional_passed'] else 'FAIL'} {label} model={'usable' if row['modeled_metrics_usable'] else 'flagged'}", flush=True)
    print(f"Completed {len(rows)} cases; functional passes {sum(r['functional_passed'] for r in rows)}; usable modeled metrics {sum(r['modeled_metrics_usable'] for r in rows)}", flush=True)

if __name__ == '__main__':
    main()
