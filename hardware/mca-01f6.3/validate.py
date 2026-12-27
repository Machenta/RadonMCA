"""Regression checks plus a DC feed sweep, using the same fitted decks."""
import csv,sys
from pathlib import Path
from spice_run import run_deck
import numpy as np
from variants import fitted
work=Path('build')
for v in ['Lite','Full']:
    folder=Path('results')/v
    rows=list(csv.DictReader(open(folder/'summary.csv')))
    assert len(rows)==len(set(r['case'] for r in rows))==142
    assert all(r['case'].startswith(v+'_') for r in rows)
    for r in rows:
        mode=r['case'].split('_')[1]
        assert int(r['overrange'])==int(mode=='overload' or mode.startswith('A9') and r['gain']=='4')
        if mode=="shape" and float(r["input_peak_us"])<5:
            # Active response regression only. These pulses need Wide for height fidelity.
            expected={0.5:.374,1:.617,2:.857}[float(r["input_peak_us"])]
            assert abs(float(r["ratio"])-expected)<.01
        if mode=='shape' and float(r['input_peak_us'])>=5:
            assert .98<float(r['ratio'])<1.01
        if mode.startswith('A9') and r['gain']=='2':assert .89<float(r['height_v'])<.94
    deck=Path(v+'.cir').read_text().split('Vsig SRC')[0].replace('build/quiet','quiet')
    for row in csv.DictReader(open('bom.csv')):
        ref=row['Ref']
        assert fitted(ref,v)==(row[v]=='fit')
        if ref[0] in 'RC':assert ('\n'+ref+' ' in deck)==fitted(ref,v)
    assert ('B4040 ' in deck)==('R25 ' in deck)==(v=='Lite')
    assert ('Vprecision ' in deck)==('Bcmd2 ' in deck)==(v=='Full')
    # Isolate feed network from the nonlinear PGA and idealize the unloaded follower.
    keep='D3 R9 R10 R20 R21 R22 R23 R24 R31 R26 Vraw Iraw .model Bsh B4040 Vprecision .temp'.split()
    deck='Reference DC test\n'+'\n'.join(line for line in deck.splitlines() if line.split() and line.split()[0] in keep)+'\nEideal MID 0 DIV 0 1\n.nodeset v(raw)=4.5 v(dump)=2.78 v(vref)=2.5\n'
    data=[]
    for ma in [3,6,12]:
        key=f'{v}_feed_{ma}'
        output=work/(key+'.dat')
        output.unlink(missing_ok=True)
        (work/(key+'.cir')).write_text(deck.replace('Iraw RAW 0 6m',f'Iraw RAW 0 {ma}m')+f"""Vsig SRC 0 0
.control
set wr_singlescale
dc Vraw 4.75 5.25 .05
wrdata {key}.dat v(raw) v(vref) v(mid) v(dump)
quit
.endc
.end
""")
        run_deck(work,key+'.cir')
        sweep=np.loadtxt(output)
        assert sweep.shape==(11,5) and np.isfinite(sweep).all()
        for supply,raw,ref,mid,dump in sweep:
            assert abs(ref-2.5)<.005 and abs(mid-1.655)<.01
            current=((raw-ref)/2200-ref/15110)*1000 if v=='Lite' else ''
            if v=='Lite':assert .25<current<2
            data.append([ma,supply,raw,ref,mid,dump,current])
    with open(folder/'feed.csv','w') as f:
        csv.writer(f).writerows([['fixed_load_mA','supply_V','RAW_V','VREF_V','MID_V','DUMP_V','U9_mA']]+data)
    print(v,'passed')
