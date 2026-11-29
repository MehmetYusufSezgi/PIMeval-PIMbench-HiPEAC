import hashlib,json,os,platform,subprocess,time
from pathlib import Path
ROOT=Path.cwd()
OUT=ROOT/'hipeac/results/host-b/20261117-activation-sign-audit'
REV='19ae831ccb522af8e66cad73677655d6e676d764'
SRC=OUT/'original-source'
def git(*args): return subprocess.check_output(['git',*args],cwd=ROOT)
paths=git('ls-tree','-r','--name-only',REV,'libpimeval','configs','app_launcher.py').decode().splitlines()
manifest={}
for path in paths:
 data=git('show',REV+':'+path)
 dest=SRC/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 manifest[path]=hashlib.sha256(data).hexdigest()
(OUT/'source-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'metadata.json').write_text(json.dumps(dict(revision=REV,host=platform.node(),platform=platform.platform(),purpose='Test whether original negative activation energy is compensated before reported broadcast totals.'),indent=2)+'\n')
commands=[]
def run(cmd,label,env=None):
 start=time.monotonic()
 with (OUT/(label+'.log')).open('w') as out:
  result=subprocess.run(cmd,cwd=SRC,env=env,stdout=out,stderr=subprocess.STDOUT,timeout=180)
 commands.append(dict(label=label,command=cmd,exit_status=result.returncode,wall_seconds=time.monotonic()-start))
 (OUT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 return result.returncode
assert run(['make','-C','libpimeval','-j4'],'original-build')==0
probe=OUT/'broadcast.cpp'
probe.write_text('''#include "libpimeval.h"
#include <vector>
#include <iostream>
int main() {
 if(pimCreateDevice(PIM_FUNCTIONAL,1,128,32,1024,8192)!=PIM_OK)return 1;
 auto id=pimAlloc(PIM_ALLOC_AUTO,1024,PIM_INT32);
 if(id<0 || pimBroadcastInt(id,7)!=PIM_OK)return 2;
 std::vector<int> result(1024);
 if(pimCopyDeviceToHost(id,result.data())!=PIM_OK)return 3;
 for(int v:result)if(v!=7)return 4;
 std::cout<<"BROADCAST VERIFIED\\n";
 pimShowStats();pimFree(id);pimDeleteDevice();return 0;
}
''')
assert run(['g++',str(probe),'-std=c++17','-O2','-Ilibpimeval/src','-Llibpimeval/lib','-lpimeval','-pthread','-o',str(OUT/'broadcast.out')],'probe-build')==0
profiles={'ddr4':'configs/taco/DDR4_8Gb_x16_3200.ini','lpddr4':'configs/lpddr/LPDDR4_8Gb_x16_2400.ini','gddr5':'configs/gddr/GDDR5_8Gb_x32.ini','hbm2':'configs/hbm/HBM2_8Gb_x128.ini'}
for target in range(4):
 for memory,profile in profiles.items():
  env={k:v for k,v in os.environ.items() if not k.startswith('PIMEVAL_')};env['LC_ALL']='C'
  cmd=['python3','app_launcher.py',str(target),str(OUT/'broadcast.out'),'--mem-config',profile,'--max-threads','4','--load-balance','1']
  status=run(cmd,f'{target}-{memory}-broadcast',env)
  print(target,memory,status,flush=True)
print('Original-source broadcast audit complete.',flush=True)
