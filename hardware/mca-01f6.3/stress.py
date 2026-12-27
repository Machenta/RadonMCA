"""F6.3 transient checks. Run after both assemblies have been simulated."""
import csv, hashlib, subprocess, zipfile, re
from pathlib import Path
from spice_run import waveform
import numpy as np
w=Path('build')
z=w/'SLVM071.zip'
if not z.exists():subprocess.run(['curl','-fsSL','https://www.ti.com/lit/zip/SLVM071','-o',z],check=True)
assert hashlib.sha256(z.read_bytes()).hexdigest()=='4088a3a91d919311cfb1b2096412100ba00a3ce2589c5d5bdb9a8bf475b57003'
with zipfile.ZipFile(z) as f:(w/'tl431.lib').write_bytes(f.read(next(n for n in f.namelist() if n.endswith('TL431.lib'))))
def run(name,deck,nodes,step,stop):
    (w/(name+'.cir')).write_text(deck+f"""
.options method=trap reltol=0.003 abstol=1n vntol=10u
.control
set wr_singlescale
set numdgt=10
tran {step}n {stop}u 0 {step}n
wrdata {name}.dat {nodes}
quit
.endc
.end
""")
    a=waveform(w,name)
    assert a[-1,0]>=stop*1e-6-1e-10
    return a
def base(v,mode='Active'):
    return (w/('' if mode=='Active' else mode)/f'{v}_shape_8_1_5_0.cir').read_text().split('Vsig SRC')[0].replace('build/quiet','quiet')
keep='R1 R2 R3 R11 R20 R21 R22 R23 R24 R31 C24 C1 C16 D1 D2 D3 .model Vraw Iraw Rsource'.split()
clamp='F6.3 isolated input clamp\n.include tl431.lib\n'+ '\n'.join(l for l in base('Lite').splitlines() if l.split() and l.split()[0] in keep)
clamp+="""
Xsh KSH 0 SENSE TL431
Vmid MID 0 1.655
Cinput CH 0 15p
Vdd VDD 0 3.3
Vhi CH h 0
Dhi h VDD esd
Vlo 0 l 0
Dlo l CH esd
.model esd D(Is=1p N=1 Rs=2)
.nodeset v(dump)=2.78 v(sense)=2.495 v(raw)=4.6
"""
with open('results/held.csv','w') as f:
    out=csv.writer(f);out.writerow(['source_V','VDD_V','peak_DUMP_V','peak_CH_V','peak_model_diode_uA'])
    for v in [5,10]:
        for supply in [3.2,3.3]:
            stim=clamp.replace('Rsource SRC IN 50','Rsource SRC IN 1').replace('Vdd VDD 0 3.3',f'Vdd VDD 0 {supply}')
            t,d,c,hi=run(f'held{v}_{supply}',stim+f'Vsig SRC 0 PULSE(0 {v} 5u 10n 10n 1.5m 5m)','v(dump) v(ch) i(Vhi)',20,1550).T
            out.writerow([v,supply,max(d),max(c),max(hi)*1e6])
with open('results/clamp.csv','w') as f:
    out=csv.writer(f);out.writerow('step_V edge_ns source_ohm idle_dump_V min_dump_V max_dump_V min_ch_V max_ch_V peak_hi_mA peak_lo_mA recovery_10mV_us'.split())
    for v in [1,-1,3,-3,5,-5,10,-10]:
      for edge in [10,1000]:
        for source in [1,50]:
            stim=clamp.replace('Rsource SRC IN 50',f'Rsource SRC IN {source}')
            a=run(f'clamp{v}_{edge}_{source}',stim+f'Vsig SRC 0 PULSE(0 {v} 5u {edge}n {edge}n 5u 1m)','v(dump) v(ch) i(Vhi) i(Vlo)',5,160)
            t,d,c,hi,lo=a.T
            assert 2.72<d[0]<2.86
            end=10+edge*.002
            late=t[(t*1e6>end)&(abs(d-d[0])>.01)]
            rec=(1e6*late[-1]-end if len(late) else 0)
            out.writerow([v,edge,source,d[0],min(d),max(d),min(c),max(c),max(hi)*1000,max(lo)*1000,rec]);f.flush()
for mode in ('Active','Wide','Hybrid','Damped'):
    prefix='' if mode=='Active' else mode
    folder=Path('results')/prefix
    # Bounding component corners and a lumped lead model, not an extracted PCB.
    with open(folder/'corners.csv','w') as f:
        out=csv.writer(f);out.writerow('assembly corner cable_pF base_V pin_max_including_spikes_mV max_edge_inclusive_difference_mV max_hold_vs_BUF_17_19us_mV'.split())
        for v in ['Lite','Full']:
            for k in [-1,0,1]:
                for cap in [10,100,250]:
                    deck=base(v,mode).replace('R9 VREF DIV 5.11k',f'R9 VREF DIV {5110*(1+k*.001)}').replace('R10 DIV 0 10k',f'R10 DIV 0 {10000*(1-k*.001)}')
                    deck=deck.replace('R4 BUF ADC 220',f'R4 BUF ADC {220*(1+k*.01)}').replace('C2 ADC 0 '+('4.7n' if mode=='Hybrid' else '470p'),f'C2 ADC 0 {(4700 if mode=='Hybrid' else 470)*(1+k*.05)}p')
                    deck=deck.replace('Cload ADC 0 10p',f"""Rlink ADC L1 2
    Lwire L1 PIN 100n
    Cload PIN 0 {cap}p
    Vclk clk 0 PULSE(0 1 1u 1n 1n 120n 2u)
    Sadc PIN hold clk 0 samp
    .model samp SW(Ron=100 Roff=1e12 Vt=.5 Vh=.1)
    Chold hold 0 5p
    Rhold hold 0 1T
    .nodeset v(hold)=1.65 v(pin)=1.65 v(mid)=1.655 v(mid2)=1.655 v(fb)=1.655 v(fb2)=1.655 v(div)=1.655 v(p1)=1.655 v(p2)=1.655 v(sig)=1.655
    Vsig SRC 0 PULSE(0 100m 10u 1u 1u 10u 10m)""")
                    t,adc,h,buf=run(f'{prefix}{v}corner{k}_{cap}',deck,'v(pin) v(hold) v(buf)',5,30).T
                    baseval=adc[t<9e-6].mean()
                    sample=np.arange(1.12,30,2)*1e-6
                    err=max(abs(np.interp(sample,t,h-buf)))
                    out.writerow([v,k,cap,baseval,1000*(adc.max()-baseval),err*1000,max(abs(np.interp(sample[8:10],t,h-buf)))*1000])
    with open(folder/'ripple.csv','w') as f:
        out=csv.writer(f);out.writerow('assembly rail freq_kHz output_mVpp'.split())
        for v in ['Lite','Full']:
            for rail in ['VDD','VREF']:
                for freq in [100,1000]:
                    deck=base(v,mode)+'Vsig SRC 0 0\n.nodeset v(fb)=1.655 v(mid)=1.655 v(div)=1.655 v(fb2)=1.655 v(mid2)=1.655\n'
                    if rail=='VDD':deck=deck.replace('Vs VDD 0 3.3',f'Vs VDD 0 SIN(3.3 5m {freq}k)')
                    else:deck=deck.replace('R9 VREF DIV','R9 INJECT DIV')+f'Vripple INJECT VREF SIN(0 5m {freq}k)\n'
                    t,a=run(f'{prefix}{v}{rail}{freq}',deck,'v(adc)',10,100).T
                    out.writerow([v,rail,freq,np.ptp(a[t>=60e-6])*1000])
