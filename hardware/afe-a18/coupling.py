"""Steady-state charge response, low-voltage dummy detector at either port."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import csv, xml.etree.ElementTree as ET
import numpy as np
from spice_run import waveform

work=Path('build')
base=(work/'6MeV.cir').read_text().split('.control')[0]
direct={'J2','J5','J6','R24'}
coupled={'J8','D1','D2','R27','R25','R26','C22'}
parts={}
for mode,required,absent in [('Direct',direct,coupled),('Coupled',coupled,direct),('Filtered',coupled|{'J2','J5','J6'},{'R24'})]:
    root=ET.parse(mode+'/MCA.xml')
    fit={r['Ref']:r for r in csv.DictReader(open(mode+'/fit.csv'))}
    fitted={c.get('ref'):c.findtext('value') for c in root.findall('components/comp')
            if c.find("property[@name='dnp']") is None}
    assert fitted=={k:r['Value'] for k,r in fit.items()}
    assert required<=fit.keys() and not (absent|{'JP4'})&fit.keys()
    pins={(n.get('ref'),n.get('pin')):net.get('name') for net in root.findall('nets/net') for n in net}
    for ref in required:
        for pair in fit[ref]['Physical pins'].split():
            pin,net=pair.split('=')
            assert pins[ref,pin]==net
    if mode!='Direct':
        assert [pins[d,i] for d in ('D1','D2') for i in ('1','2')]==['AUXQ','0','0','AUXQ']
    parts[mode]=[f'{r} {pins[r,"1"]} {pins[r,"2"]} {fitted[r]}' for r in sorted(required) if r[0] in 'RC']
assert parts['Direct']==['R24 ANODE SUM 1.5k']
assert parts['Coupled']==['C22 AUXQ BLOCK 10n','R25 BLOCK SUM 1.5k','R26 AUXQ 0 10meg','R27 PORT AUXQ 1k']

def run(case):
    mode,cap,leak,lead=case
    stem='_'.join(map(str,case))
    omit={'RJP4','R24','Vext','Cdet','Ileak'}
    port='ANODE'
    lines=parts[mode].copy()
    if mode!='Direct':
        lines+=['D1 0 AUXQ LIMIT','D2 AUXQ 0 LIMIT','.model LIMIT D(Is=2.52n N=1.75 Rs=0.57 Cjo=4p)']
    if mode=='Coupled':
        omit.update(['Rselect','RwireA','RwireK'])
        port='PORT'
        lines+=['Vdummy DK 0 10','RwireA PORT DA 100m']
    if mode=='Filtered':
        omit.update(['Rselect','RwireA'])
        port='PORT'
        lines+=['Vext EXT 0 10','Rselect LIMIT RAW 30m','RwireA PORT DA 100m']
    lines+=[f'Cdet DK DA {cap}p',f'Ileak DK DA {leak}n']
    if lead: lines.append(f'Clead {port} 0 {lead}p')
    deck='\n'.join(l for l in base.splitlines() if l.split()[0] not in omit)
    deck+='\n'+'\n'.join(lines)+f"""
.control
set wr_singlescale
tran 40n 160u
wrdata {stem}.dat v(csa) v(out) v(da) v(dk)
quit
.endc
.end
"""
    (work/(stem+'.cir')).write_text(deck)
    t,c,y,a,b=waveform(work,stem).T
    assert t[-1]>=159.9e-6
    pre=(t>15e-6)&(t<19e-6)
    window=(t>=20e-6)&(t<60e-6)
    peak=np.where(window)[0][np.argmax(y[window])]
    dc=c[pre].mean()
    return [*case,*np.round([a[pre].mean(),(b-a)[pre].mean(),dc,1000*(y[peak]-y[pre].mean()),t[peak]*1e6-20],6),
            'rail risk' if dc<.2 or dc>4.8 else 'inside screen']

cases=product(parts,[95,500],[2,100,150],[0,50])
with ThreadPoolExecutor(5) as pool:
    rows=list(pool.map(run,cases))
with open('results/coupling.csv','w') as f:
    out=csv.writer(f)
    out.writerow('assembly Cdet_pF leakage_nA extra_pF anode_V reverse_V CSA_idle_V TP8_peak_mV peak_us CSA_idle_screen'.split())
    out.writerows(rows)
