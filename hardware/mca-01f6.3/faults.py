"""Simulation only. Never populate these fault cases on a powered board."""
import csv, re, itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from spice_run import waveform
w=Path('build')
def test(args):
    assembly,mode,fault,source=args[:4]
    edge=100 if len(args)==4 else args[4]
    key=f'{assembly}_generator_{mode}_1'
    deck=(w/(key+'.cir')).read_text().split('.control')[0]
    assert 'F6.3' in deck
    name=f'fault_{assembly}_{mode}_{fault}_{source}_{edge}'
    missing={'open26':['C26'],'open27':['C27'],'both_open':['C26','C27'],'open25':['C25'],'links_only25':['C26','C27'],'links_shunts':['C25']}
    for ref in missing.get(fault,[]):
        deck,n=re.subn('(?m)^'+ref+' .*\n','',deck)
        assert n==1
    for ref in {'link32':['R32'],'link33':['R33'],'links_caps':['R32','R33'],'links_only25':['R32','R33'],'links_shunts':['R32','R33']}.get(fault,[]):
        deck,n=re.subn('(?m)^('+ref+' .* )1.5k$',r'\g<1>30m',deck)
        assert n==1
    if source:
        # Exploratory unity buffer with a dominant pole and 300 ohm open-loop output.
        # This is a sensitivity test, not a vendor PGA macromodel.
        i=1 if assembly=='Lite' else 2
        old=f'Ebuf{i} P{i} 0 pole{i} 0 1'
        assert old in deck
        deck=deck.replace(old,f'''Gtest 0 err pole{i} P{i} {2*np.pi*source*1e-3}
Rtest err 0 10meg
Ctest err 0 1n
Etest drive 0 err 0 1
Rout drive P{i} 300''')
    deck=deck.replace('10u 1u 1u 10u',f'30u {edge}n {edge}n 10u')
    deck+=f'''.control
set wr_singlescale
set numdgt=10
tran 10n 90u 0 10n
wrdata {name}.dat v(buf) v(adc) v(p2)
quit
.endc
.end
'''
    (w/(name+'.cir')).write_text(deck)
    t,b,a,p=waveform(w,name).T
    assert t[-1]>89.99e-6 and np.isfinite([b,a,p]).all()
    idle=(t>15e-6)&(t<29e-6)
    tail=t>70e-6
    peak=(t>30e-6)&(t<40e-6)
    return [*args,*[round(1000*x,4) for x in (np.ptp(b[idle]),np.ptp(b[tail]),np.ptp(a[tail]),max(a[peak])-a[0],max(p[peak])-p[0],max(b[peak])-b[0])]]
jobs=[(a,m,f,s) for a,m,s in itertools.product(('Lite','Full'),('Active','Hybrid','Damped','Wide'),(0,2,12))
      for f in (['nominal'] if m=='Wide' else ['nominal','open26','open27','both_open','open25','link32','link33','links_caps','links_only25','links_shunts'])]
def matrix(filename,jobs):
  with ThreadPoolExecutor(5) as pool, open('results/'+filename,'w') as file:
    writer=csv.writer(file)
    writer.writerow(['assembly','mode','fault','extra_buffer_MHz']+(['edge_ns'] if len(jobs[0])==5 else [])+'idle_BUF_mVpp late_BUF_mVpp late_ADC_mVpp peak_ADC_mV peak_P2_mV peak_TP9_mV'.split())
    writer.writerows(pool.map(test,jobs))

if __name__=='__main__':
    import sys
    if '--bench-only' not in sys.argv:
        matrix('faults.csv',jobs)
    matrix('bench_faults.csv',[(*j,1000) for j in jobs if j[3]==0 and j[2] in ('nominal','open26','open27')])
