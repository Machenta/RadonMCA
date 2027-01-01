"""Check actual KiCad copper, rather than router intent."""
import json
rules=json.load(open("MCA.kicad_pro"))["board"]["design_settings"]["rules"]
assert min(rules["min_clearance"], rules["min_track_width"]) >= .2
from collections import Counter
import pcbnew as k
b=k.LoadBoard('MCA.kicad_pcb')
assert b.GetCopperLayerCount()==4
planes={k.In1_Cu:'0',k.In2_Cu:'VDD'}
assert len(b.Zones())==2
for zone in b.Zones():
    layer=zone.GetLayer()
    assert zone.GetNetname()==planes.pop(layer)
    fill=zone.GetFilledPolysList(layer)
    main=max(fill.Outline(i).Area() for i in range(fill.OutlineCount()))/1e12
    assert main>0.90*(97*75-4*6.5**2)
    print(b.GetLayerName(layer),zone.GetNetname(),'largest fill outline %.1f mm²'%main)
assert not planes
length=Counter()
pulse={'IN','AC','SIG','CH','P1','P2','SKJ','SKIN','BUF','ADC'}
spi={'SCK','MOSI','CS1','CS2'}
for t in b.GetTracks():
    name=t.GetNetname()
    if isinstance(t,k.PCB_VIA):
        assert name not in pulse
        continue
    layer=t.GetLayer()
    assert layer in (k.F_Cu,k.B_Cu)
    if name in pulse:assert layer==k.F_Cu
    length[name,layer]+=k.ToMM(t.GetLength())
for net in sorted(pulse|spi):
    top,bottom=length[net,k.F_Cu],length[net,k.B_Cu]
    assert top+bottom>0
    if net in spi:assert bottom>(.9 if net in ("SCK","MOSI") else .75)*(top+bottom)
    print(f'{net:6}  top {top:5.1f} mm  bottom {bottom:5.1f} mm')
from math import hypot
for z in b.Zones():
    fill=z.GetFilledPolysList(z.GetLayer())
    gaps=[k.ToMM(fill.Distance(fp.GetPosition()))-1.6 for fp in b.GetFootprints() if fp.GetReference().startswith("H")]
    print(b.GetLayerName(z.GetLayer()),'M3 wall gaps mm',gaps)
    assert len(gaps)==4 and min(gaps)>=1
def gap(track,pad):
    x,y=k.ToMM(pad.GetPosition())
    a,c=k.ToMM(track.GetStart())
    u,v=k.ToMM(track.GetEnd())
    dx,dy=u-a,v-c
    f=max(0,min(1,((x-a)*dx+(y-c)*dy)/(dx**2+dy**2 or 1)))
    return hypot(x-a-f*dx,y-c-f*dy)-k.ToMM(track.GetFrontWidth() if isinstance(track,k.PCB_VIA) else track.GetWidth())/2-max(k.ToMM(pad.GetSize()))/2
for r in ['U1','U2']:
    for i in ['2','3']:
        pad=b.FindFootprintByReference(r).FindPadByNumber(i)
        distance=min(gap(t,pad) for t in b.GetTracks() if t.GetNetname() in spi)
        print(f'{r}.{i} SPI clearance lower bound {distance:.3f} mm')
        assert distance>1
for t in b.GetTracks():
    if t.GetNetname() in 'VDD 0 RAW PROT PWR MID MID2 DUMP VREF'.split() and not isinstance(t,k.PCB_VIA):
        assert k.ToMM(t.GetWidth())==.5
# Include vias, both sides of the series resistors and all pads.
# Enclose each pad in a circle covering even rectangular corners.
def shapes(net):
    for p in b.GetPads():
        if p.GetNetname()==net:
            yield k.SEG(p.GetPosition(),p.GetPosition()),hypot(*k.ToMM(p.GetSize()))/2
    for t in b.GetTracks():
        if t.GetNetname()==net:
            w=t.GetFrontWidth() if isinstance(t,k.PCB_VIA) else t.GetWidth()
            yield k.SEG(t.GetStart(),t.GetEnd()),k.ToMM(w)/2
bus=[s for n in spi|{'CLK_IN','DATA_IN','SEL1','SEL2'} for s in shapes(n)]
for n in ['P1','P2','SKJ','SKIN','BUF','ADC']:
    gap_mm=min(k.ToMM(a.Distance(c))-r-s for a,r in shapes(n) for c,s in bus)
    print(n,'to SPI conservative projected clearance %.3f mm'%gap_mm)
    assert gap_mm>1
supply=[s for n in ('PWR','PROT','RAW') for s in shapes(n)]
for n in ('IN','AC','SIG','CH','P1','P2','SKJ','SKIN','BUF','ADC'):
    clearance=min(k.ToMM(a.Distance(c))-r-s for a,r in shapes(n) for c,s in supply)
    print(n,'to unregulated supply projected clearance lower bound %.2f mm'%clearance)
    assert clearance>1
tp=b.FindFootprintByReference('TP5').FindPadByNumber('1')
clearance=min(k.ToMM(a.Distance(tp.GetPosition()))-r-hypot(*k.ToMM(tp.GetSize()))/2
              for n in ('CH','SIG') for a,r in shapes(n))
print('TP5 to CH/SIG projected clearance lower bound %.2f mm'%clearance)
assert clearance>5
