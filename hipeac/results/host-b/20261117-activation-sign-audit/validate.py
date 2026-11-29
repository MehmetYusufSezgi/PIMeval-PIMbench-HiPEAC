import csv,hashlib,json,re
from pathlib import Path
OUT=Path(__file__).resolve().parent
rows=[]
for stage,prefix in [('original',''),('first-fix-only','first-fix-')]:
 for target in range(4):
  for memory in ('ddr4','lpddr4','gddr5','hbm2'):
   log=(OUT/f'{prefix}{target}-{memory}-broadcast.log').read_text()
   assert 'BROADCAST VERIFIED' in log
   assert 'PIM-Error' not in log
   m=re.search(r'broadcast.int32.[hv]\s*:\s*1\s+(\S+)\s+(\S+)',log)
   assert m
   section=log.split('PIM Command Stats:')[1]
   total=re.search(r'TOTAL -+\s*:\s*1\s+(\S+)\s+(\S+)',section)
   assert total and m.groups()==total.groups()
   rows.append(dict(stage=stage,target=target,memory=memory,verified=True,command_count=1,runtime_ms=m[1],energy_mj=m[2]))
checks=[]
for target in range(4):
 for memory in ('ddr4','lpddr4','gddr5','hbm2'):
  a=next(r for r in rows if r['stage']=='original' and r['target']==target and r['memory']==memory)
  b=next(r for r in rows if r['stage']=='first-fix-only' and r['target']==target and r['memory']==memory)
  expected={'lpddr4':128*1632/1e9,'gddr5':128*3408/1e9}.get(memory,0) if target==3 else 0
  delta=float(b['energy_mj'])-float(a['energy_mj'])
  assert abs(delta-expected)<=1e-6
  assert a['runtime_ms']==b['runtime_ms']
  checks.append(dict(target=target,memory=memory,observed_energy_delta_mj=delta,expected_energy_delta_mj=expected,passed=True))
with (OUT/'summary.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
(OUT/'validation.json').write_text(json.dumps(dict(verified_cases=len(rows),paired_checks=checks,passed=True),indent=2)+'\n')
(OUT/'artifact-sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file() and p.suffix in ('.out','.cpp','.py','.h')},indent=2)+'\n')
print('32/32 broadcasts verified; 16/16 paired deltas match first-issue-only algebra.')
