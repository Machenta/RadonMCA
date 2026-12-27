import csv
def rows(file):
 with open(file) as f:return list(csv.DictReader(f))
for v,n in [('Full',81),('Lite',69)]:
 base=rows(v+'-BOM.csv')
 assert len(base)==n and base==rows(v+'-Active-BOM.csv')
 for m in ['Active','Hybrid','Wide','Damped']:
  parts={x['Ref']:x['Value'] for x in rows(v+'-'+m+'-BOM.csv')}
  assert len(parts)==n-3*(m=='Wide')
  assert parts['R32']==parts['R33']==('0' if m=='Wide' else '1.5k')
  assert parts['C2']==('4.7n' if m=='Hybrid' else '470p') and parts['R4']=='220'
  assert [parts.get(r) for r in ['C25','C26','C27']]==([None,None,None] if m=='Wide' else ['680p' if m=='Damped' else '1n','270p','200p'])
  f=[r for r in rows('results/filters.csv') if r['assembly']==v and r['mode']==m]
  assert len(f)==17 and all(float(r['peak_dB'])<.2 for r in f)
  assert len([r for r in rows('results/generator.csv') if r['assembly']==v and r['mode']==m])==4
loops=rows('results/loop.csv')
assert len(loops)==40 and min(float(r['phase_margin_deg']) for r in loops)>60
print('Verified eight populations, 136 frequency sweeps, 32 pulser results and 40 loop screens.')
# These bounds test model drift and fault discrimination, not physical production limits.
import itertools, math
for mode in ('Wide','Active','Damped','Hybrid'):
 folder='results/'+('' if mode=='Active' else mode+'/')
 for name,fields,axes in [
    ('corners',['assembly','corner','cable_pF'],[('Full','Lite'),('-1','0','1'),('10','100','250')]),
    ('ripple',['assembly','rail','freq_kHz'],[('Full','Lite'),('VDD','VREF'),('100','1000')])]:
  data=rows(folder+name+'.csv')
  expected=set(itertools.product(*axes))
  assert len(data)==len(expected) and {tuple(r[k] for k in fields) for r in data}==expected
  assert all(math.isfinite(float(x)) for r in data for k,x in r.items() if k not in fields)
for file,count in [('faults',186),('bench_faults',20)]:
 data=rows('results/'+file+'.csv')
 assert len(data)==len({(r['assembly'],r['mode'],r['fault'],r['extra_buffer_MHz']) for r in data})==count
 for r in data:
  swing=float(r['late_BUF_mVpp'])
  if r['fault'] in ('open26','open27','nominal'):assert swing<1
  if r['fault']=='both_open':assert swing>2000
print('Verified 72 sampled-load cases, 32 ripple cases and 206 fault/control runs.')
faults=rows('results/faults.csv')
for case in ['links_only25','links_shunts']:
 assert sum(r['fault']==case for r in faults)==18
assert any(r['fault']=='links_only25' and float(r['idle_BUF_mVpp'])>500 for r in faults)
assert all(math.isfinite(float(r['peak_TP9_mV'])) for r in rows('results/bench_faults.csv'))
