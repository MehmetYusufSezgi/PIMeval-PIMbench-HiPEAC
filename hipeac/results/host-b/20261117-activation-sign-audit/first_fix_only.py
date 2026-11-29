"""Run after reproduce.py; change only the two activation terms in scratch sources."""
import hashlib,json,os,subprocess
from pathlib import Path
ROOT=Path.cwd();OUT=ROOT/'hipeac/results/host-b/20261117-activation-sign-audit';SRC=OUT/'original-source'
commands=[]
def run(cmd,label,env=None):
 with (OUT/(label+'.log')).open('w') as out:
  r=subprocess.run(cmd,cwd=SRC,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=120)
 commands.append(dict(label=label,command=cmd,exit_status=r.returncode))
 (OUT/'first-fix-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 assert r.returncode==0,(label,r.returncode)
original_headers={}
for kind in ('LPDDR','GDDR'):
 header=SRC/f'libpimeval/src/pimParams{kind}Dram.h'
 original=header.read_text()
 original_headers[header]=original
 old='m_VDD * ((m_IDD0 * m_tRP) - (m_IDD3N * m_tRAS))'
 assert old in original
 changed=original.replace(old,'m_VDD * ((m_IDD0 * m_tRAS) - (m_IDD3N * m_tRAS))')
 header.write_text(changed)
 (OUT/f'first-fix-pimParams{kind}Dram.h').write_text(changed)
 run(['g++','-std=c++17','-O3','-DPIM_SIM_TARGET=PIM_DEVICE_NONE','-c',f'libpimeval/src/pimParams{kind}Dram.cpp','-o',f'libpimeval/build/pimParams{kind}Dram.o'],f'first-fix-build-{kind}')

run(['g++','-std=c++17','-O3','-DPIM_SIM_TARGET=PIM_DEVICE_NONE','-c','libpimeval/src/pimParamsDram.cpp','-o','libpimeval/build/pimParamsDram.o'],'first-fix-build-factory')
for header,original in original_headers.items(): header.write_text(original)
run(['ar','rcs','libpimeval/lib/libpimeval.a','libpimeval/build/pimParamsLPDDRDram.o','libpimeval/build/pimParamsGDDRDram.o','libpimeval/build/pimParamsDram.o'],'first-fix-archive')
run(['g++',str(OUT/'broadcast.cpp'),'-std=c++17','-O2','-Ilibpimeval/src','-Llibpimeval/lib','-lpimeval','-pthread','-o',str(OUT/'first-fix-broadcast.out')],'first-fix-probe-build')
profiles={'ddr4':'configs/taco/DDR4_8Gb_x16_3200.ini','lpddr4':'configs/lpddr/LPDDR4_8Gb_x16_2400.ini','gddr5':'configs/gddr/GDDR5_8Gb_x32.ini','hbm2':'configs/hbm/HBM2_8Gb_x128.ini'}
for target in range(4):
 for memory,profile in profiles.items():
  env={k:v for k,v in os.environ.items() if not k.startswith('PIMEVAL_')};env['LC_ALL']='C'
  run(['python3','app_launcher.py',str(target),str(OUT/'first-fix-broadcast.out'),'--mem-config',profile,'--max-threads','4','--load-balance','1'],f'first-fix-{target}-{memory}-broadcast',env)
print('16 first-fix-only broadcast cases completed.')
