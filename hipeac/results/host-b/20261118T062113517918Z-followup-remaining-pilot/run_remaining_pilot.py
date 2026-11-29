#!/usr/bin/env python3
"""Archive remaining-application build audit and independently checked small cases."""
import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import resource
import shlex
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
sys.dont_write_bytecode = True
import run_energy_regression as base
from run_architecture_sweep import TARGETS

ROOT=base.ROOT
REMAINING=('aes','brightness','filter-by-key','histogram','image-downsampling','kmeans',
           'random-forest','triangle-count','vgg13','vgg16','vgg19')
BAD=re.compile(r'wrong\s+(?:answer|pim)|incorrect\s+result|PIM-Error|assertion.*failed|'
               r'\babort(?:ed)?\b|terminate called|segmentation fault|traceback|'
               r'\b\w*_MISMATCH\b|does not match|verification failed|Result: FAILED',re.I)

def bmp(path,width,height):
    stride=(width*3+3)//4*4
    data=bytearray()
    for y in range(height):
        row=bytes((x*37+y*71+c*89)%256 for x in range(width) for c in range(3))
        data.extend(row+b'\0'*(stride-len(row)))
    header=struct.pack('<2sIHHI',b'BM',54+len(data),0,0,54)
    header+=struct.pack('<IiiHHIIiiII',40,width,height,1,24,0,len(data),2835,2835,0,0)
    path.write_bytes(header+data)

def limits():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timeout',type=int,default=45)
    parser.add_argument('--focus',choices=['all','followup'],default='all')
    args=parser.parse_args()
    run=ROOT/'hipeac/results/host-b'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'-'+args.focus+'-remaining-pilot')
    run.mkdir(parents=True)
    print('Saving results to '+str(run.relative_to(ROOT)),flush=True)
    def save(name,obj): (run/name).write_text(json.dumps(obj,indent=2)+'\n')
    (run/'commit.txt').write_text(base.git('rev-parse','HEAD'))
    (run/'working-tree.txt').write_text(base.git('status','--short'))
    (run/'source-changes.patch').write_text(base.git('diff','HEAD','--','libpimeval','PIMbench','util','tests'))
    for path in [Path(__file__),Path(base.__file__),ROOT/'hipeac/scripts/run_architecture_sweep.py',ROOT/'hipeac/diagnostics/verify_remaining_kernels.cpp']:
        shutil.copyfile(path,run/path.name)
    env={k:v for k,v in os.environ.items() if not k.startswith('PIMEVAL_')}
    env.update(LC_ALL='C',OMP_NUM_THREADS='1')
    save('environment.json',dict(host=platform.node(),platform=platform.platform(),python=sys.version,
        focus=args.focus,timeout_seconds=args.timeout,address_space_limit_bytes=3*1024**3,core_dumps=False,
        geometry=base.COMMON,load_balance=1,wall_time_scope='launcher, host work, simulator and verification',
        model_stage='existing two energy corrections; deferred copy-energy concern unchanged'))
    for memory,(_,profile) in base.PROFILES.items(): shutil.copyfile(ROOT/profile,run/(memory+'.ini'))
    fixtures=run/'fixtures';fixtures.mkdir()
    for width in (8,12): bmp(fixtures/f'pattern-{width}x8.bmp',width,8)
    for name,edges in [('cycle',[(i,(i+1)%12) for i in range(12)]),
                       ('four-triangles',[(i,j) for i in range(4) for j in range(i+1,4)]+[(i,i+1) for i in range(3,11)])]:
        (fixtures/(name+'.edges')).write_text(''.join(f'{a} {b}\n{b} {a}\n' for a,b in edges))
    # Deterministic AES-256 ECB fixture. OpenSSL supplies an independent ciphertext oracle.
    (fixtures/'aes-plain.bin').write_bytes(bytes((i*29+7)%256 for i in range(64)))
    key=bytes(range(32));(fixtures/'aes-key.bin').write_bytes(key)
    builds=[]
    def build(cmd,label):
        (run/(label+'.command.txt')).write_text(shlex.join(cmd)+'\n')
        started=time.perf_counter()
        try:
            with (run/(label+'.log')).open('w') as stream:
                result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=180)
            status=result.returncode
        except subprocess.TimeoutExpired: status='timeout'
        builds.append(dict(label=label,command=cmd,exit_status=status,wall_seconds=time.perf_counter()-started))
        save('builds.json',builds)
        print(f'BUILD {label}: {status}',flush=True)
        return status==0
    if not build(['make','-C','libpimeval','clean'],'build-library-clean'): return 2
    if not build(['make','-C','libpimeval','-j4'],'build-library'): return 2
    selected=REMAINING if args.focus=='all' else ('aes','filter-by-key')
    stock={k:build(['make','-C',f'PIMbench/{k}/PIM','-B','-j2'],f'build-{k}') for k in selected}
    functional=args.focus=='all' and build(['make','-C','tests/test-functional','-B','-j2'],'build-functional')
    harness={}
    for kernel,macro in [('aes','AES'),('kmeans','KMEANS'),('random-forest','RF')]:
        if args.focus=='followup' and kernel!='aes': continue
        cmd=['g++','-std=c++17','-O3','-Wall','-Wno-unknown-pragmas',f'-DAUDIT_{macro}',
             '-Ilibpimeval/include','-Iutil','hipeac/diagnostics/verify_remaining_kernels.cpp']
        if kernel=='aes': cmd+=['PIMbench/aes/PIM/PIMAuxilary.cpp']
        cmd+=['-Llibpimeval/lib','-lpimeval','-pthread','-o',str(run/(kernel+'-verified.out'))]
        harness[kernel]=build(cmd,'build-'+kernel+'-harness')
    filter_source=(ROOT/'PIMbench/filter-by-key/PIM/filter.cpp').read_text()
    if stock.get('filter-by-key'):
        filter_source=filter_source.replace('srand((unsigned)time(NULL));','srand(1);')
        original_marker='    pimShowStats();'
        assert filter_source.count(original_marker)==1
        filter_source=filter_source.replace(original_marker,"""    bool auditMatch = true;
    for (uint64_t i=0; i<inVectorSize; ++i)
      auditMatch = auditMatch && ((bitMap[i]!=0) == (inVector[i] < static_cast<uint64_t>(key)));
    std::cout << (auditMatch ? \"FILTER_BITMAP_VERIFIED\\n\" : \"FILTER_BITMAP_MISMATCH\\n\");
    pimShowStats();
    pimFree(srcObj1); pimFree(srcObj2); delete[] bitMapTemp;
    pimDeleteDevice();
    return auditMatch ? 0 : 1;
""")
        (run/'filter-bounded.cpp').write_text(filter_source)
        filter_ok=build(['g++','-std=c++17','-O3','-Wno-unknown-pragmas','-Ilibpimeval/include','-Iutil',str(run/'filter-bounded.cpp'),'-Llibpimeval/lib','-lpimeval','-pthread','-o',str(run/'filter-bounded.out')],'build-filter-bounded')
    else: filter_ok=False
    oracle=build(['openssl','enc','-aes-256-ecb','-K',key.hex(),'-nosalt','-nopad','-in',str(fixtures/'aes-plain.bin'),'-out',str(fixtures/'aes-expected.bin')],'fixture-openssl')
    save('fixture-manifest.json',{str(p.relative_to(run)):base.sha256(p) for p in fixtures.iterdir()})
    sources=base.git('ls-files','libpimeval','PIMbench','util','tests','app_launcher.py','Makefile.common').splitlines()
    inputs=[p for p in sources if (ROOT/p).is_file()]
    inputs+=['libpimeval/lib/libpimeval.a','hipeac/diagnostics/verify_remaining_kernels.cpp',str(Path(__file__).relative_to(ROOT))]
    binaries=list(ROOT.glob('PIMbench/*/PIM/*.out'))+[ROOT/'tests/test-functional/test-functional.out']+list(run.glob('*.out'))
    save('input-sha256.json',{str(p.relative_to(ROOT)):base.sha256(p) for p in [ROOT/p for p in inputs]+binaries if p.is_file()})
    cases=[]
    for width in (8,12):
        image=str(fixtures/f'pattern-{width}x8.bmp')
        for k,exe,marker in [('brightness','brightness','Correct!'),('histogram','hist','Correct!'),('image-downsampling','image-downsampling','PIM Result matches CPU result')]:
            if stock.get(k): cases.append(dict(name=f'{k}-{width}x8',workload=k,binary=str(ROOT/f'PIMbench/{k}/PIM/{exe}.out'),args=['-i',image,'-v','t'],markers=[marker],verification='upstream CPU reference with deterministic BMP fixture'))
    if stock.get('triangle-count'):
        for name,count in [('cycle',0),('four-triangles',4)]:
            cases.append(dict(name='triangle-count-'+name,workload='triangle-count',binary=str(ROOT/'PIMbench/triangle-count/PIM/tc.out'),args=['-i',str(fixtures/(name+'.edges')),'-v','t'],markers=[f'PIM count ({count}) matches CPU count({count})'],verification='upstream CPU reference plus independent known graph count'))
    for kernel,markers in [('aes',['AES_ENCRYPT_VERIFIED_OPENSSL','AES_DECRYPT_VERIFIED']),('kmeans',['KMEANS_VERIFIED']),('random-forest',['RF_VERIFIED'])]:
        if harness.get(kernel) and (kernel!='aes' or oracle):
            argv=[str(fixtures/n) for n in ('aes-plain.bin','aes-key.bin','aes-expected.bin')] if kernel=='aes' else []
            cases.append(dict(name=kernel+'-oracle',workload=kernel,binary=str(run/(kernel+'-verified.out')),args=argv,markers=markers,verification='external harness calling unchanged upstream kernel; independent known expected outputs'))
    if filter_ok:
        for key in (0,500,1000):
            cases.append(dict(name=f'filter-key-{key}',workload='filter-by-key',binary=str(run/'filter-bounded.out'),args=['-n','1024','-k',str(key)],markers=['FILTER_BITMAP_VERIFIED'],verification='instrumented upstream PIM sequence; deterministic seed; every bitmap entry checked; host cache-flush/postprocessing skipped'))
    if functional:
        cases.append(dict(name='test-functional',workload='test-functional',binary=str(ROOT/'tests/test-functional/test-functional.out'),args=[],markers=['Result: COMPLETED'],verification='upstream integer/floating-point functional checks',functional_suite=True))
    save('case-plan.json',cases)
    save('pending.json',{
        'filter-by-key':'Bounded PIM pipeline only: deterministic seed and added bitmap oracle; exits before fixed 4 GiB host cache flush and uninitialized false bitmap postprocessing. Full application remains unverified.',
        'vgg13/vgg16/vgg19':'Build audited only. Fixed full network dimensions; -v changes weight handling but does not run an end-to-end CPU reference. Needs defined model/input fixtures and resource/verification plan.',
        'other_device_enums_and_misc_tests':'This capture uses the four launcher targets; other library device targets and misc-bench remain pending.'})
    rows=[]
    for tid,target in enumerate(TARGETS):
        for memory,(protocol,profile) in base.PROFILES.items():
            for case in cases:
                label=f'{tid}-{memory}-{case["name"]}'
                cmd=[sys.executable,'app_launcher.py',str(tid),case['binary'],'--mem-config',profile,*base.COMMON,'--load-balance','1',*case['args']]
                (run/(label+'.command.txt')).write_text(shlex.join(cmd)+'\n')
                started=time.perf_counter()
                try:
                    with (run/(label+'.log')).open('w') as stream:
                        result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=args.timeout,preexec_fn=limits)
                    status=result.returncode
                except subprocess.TimeoutExpired: status='timeout'
                (run/(label+'.exit-status')).write_text(str(status)+'\n')
                text=(run/(label+'.log')).read_text(errors='replace')
                errors=[m.group(0) for m in BAD.finditer(text)]
                required=case['markers']+['Memory Protocol: '+protocol,'Simulation Target = '+target]
                missing=[m for m in required if m not in text]
                warnings=list(dict.fromkeys(line.strip() for line in text.splitlines() if 'PIM-Warning' in line or 'unsupported' in line.lower() or 'not available' in line.lower()))
                sections=text.split('PIM Command Stats:')[1:]
                totals=[]
                for section in sections:
                    m=re.search(r'TOTAL -+\s*:\s*(\d+)\s+'+base.NUMBER+r'\s+'+base.NUMBER,section)
                    if m: totals.append((int(m[1]),float(m[2]),float(m[3])))
                copy_totals=re.findall(r'TOTAL -+\s*:\s*(\d+) bytes\s+'+base.NUMBER+r' ms Estimated Runtime\s+'+base.NUMBER+r' mj Estimated Energy',text)
                passed=status==0 and not errors and not missing
                screened=bool(passed and totals and copy_totals and not warnings and all(math.isfinite(v) for t in totals for v in t) and all(t[1]>0 and t[2]>=0 for t in totals) and not case.get('functional_suite'))
                row=dict(case=label,architecture=target,memory=memory,workload=case['workload'],exit_status=status,
                    simulator_wall_seconds=time.perf_counter()-started,functional_passed=passed,
                    verification_evidence=case['verification'],model_screen_passed=screened,
                    statistics_sections=len(totals),pim_command_count=sum(t[0] for t in totals),
                    pim_command_runtime_ms=sum(t[1] for t in totals),pim_command_energy_mj=sum(t[2] for t in totals),
                    total_copy_bytes=sum(int(t[0]) for t in copy_totals),copy_runtime_ms=sum(float(t[1]) for t in copy_totals),
                    reported_copy_energy_mj_diagnostic=sum(float(t[2]) for t in copy_totals),
                    model_warnings='\n'.join(warnings),errors='; '.join(errors+['missing: '+m for m in missing]))
                # An AES harness must produce both encryption and decryption statistics.
                if case['workload']=='aes' and len(totals)!=2:
                    row['functional_passed']=False;row['model_screen_passed']=False;row['errors']+='; expected two AES statistics sections'
                rows.append(row)
                with (run/'summary.csv').open('w',newline='') as stream:
                    writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
                save('validation.json',dict(expected_cases=16*len(cases),completed_cases=len(rows),functional_passed=sum(r['functional_passed'] for r in rows),model_screen_passed=sum(r['model_screen_passed'] for r in rows),cases=rows))
                print(f"{'PASS' if row['functional_passed'] else 'FAIL'} {label} model={'screened' if screened else 'flagged'}",flush=True)
    save('completion.json',dict(execution_complete=len(rows)==16*len(cases),build_failures=[b for b in builds if b['exit_status']!=0],functional_failures=sum(not r['functional_passed'] for r in rows)))
    print(f"Completed {len(rows)} cases; {sum(r['functional_passed'] for r in rows)} verification passes. Results: {run.relative_to(ROOT)}",flush=True)
    return 0 if all(r['functional_passed'] for r in rows) and all(b['exit_status']==0 for b in builds) else 1

if __name__=='__main__': sys.exit(main())
