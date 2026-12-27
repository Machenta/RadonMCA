"""Audit saved KiCad copper independently of the schematic generator."""
import csv, math
import pcbnew as k
from variants import fitted

intent = {
    'R32':'P2 SKJ','R33':'SKJ SKIN','C25':'SKJ BUF','C26':'SKIN 0','C27':'SKIN 0',
    'U1':'P1 CH MID 0 CS1 MOSI SCK VDD', 'U2':'P2 P1 MID2 0 CS2 MOSI SCK VDD',
    'U3':'REFBUF FB DIV 0 SKIN BUF BUF VDD', 'U4':'DRV2 FB2 DIV 0 MID REST REST VDD',
    'U5':'0 RAW VDD', 'U6':'NC RAW NC 0 NC VREF NC NC',
    'U7':'RST MID 0 0 0 0 0 0 0 0 0 0 CLEAR VDD', 'U8':'KSH 0 SENSE','R31':'DUMP KSH','C24':'DUMP 0', 'U9':'0 VREF 0',
    'J1':'IN 0', 'J2':'ADC 0', 'J3':'0 CLK_IN DATA_IN SEL1 SEL2', 'J4':'PWR 0',
    'J5':'CLEAR 0','J6':'MON 0','J7':'IN 0','D1':'DUMP SIG','D2':'SIG 0','D3':'PROT PWR',
    'R25':'P1 P2','R26':'RAW VREF','R27':'CLK_IN SCK','R28':'DATA_IN MOSI',
    'R29':'SEL1 CS1','R30':'SEL2 CS2','R13':'VREF CL','C11':'CL 0'
}
for i,net in enumerate('PWR VDD VREF MID P1 P2 ADC 0 BUF 0'.split(),1):
    intent['TP'+str(i)] = net
rows = {r['Ref']:r for r in csv.DictReader(open('bom.csv'))}
def xy(p):
    return k.ToMM(p.GetPosition())
for variant in ('master','Lite','Full'):
    b=k.LoadBoard(('' if variant=='master' else 'assemblies/'+variant+'/')+'MCA.kicad_pcb')
    parts={f.GetReference():f for f in b.GetFootprints() if not f.GetReference().startswith('H')}
    assert parts.keys()==rows.keys() and intent.keys()<=parts.keys()
    pads={}
    for ref,f in parts.items():
        row=rows[ref]
        assert f.GetValue()==row['Value'] and str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==row['KiCad footprint'],ref
        if variant!='master':
            assert (not f.IsDNP())==fitted(ref,variant)==(row[variant]=='fit'),ref
        expected=dict(x.split('=') for x in row['Physical pins'].split())
        if ref in intent:
            assert expected==dict(zip(map(str,range(1,30)),intent[ref].split())),ref
        assert set(expected)=={p.GetNumber() for p in f.Pads()},ref
        for p in f.Pads():
            net=p.GetNetname()
            assert ('NC' if net.startswith('unconnected-') else net)==expected[p.GetNumber()],(ref,net)
            pads[ref+'.'+p.GetNumber()]=p
    assert [p.GetNumber() for p in sorted(parts['U8'].Pads(),key=xy)]==['3','2','1']
    print(variant,len(parts),'footprints checked,',sum(not f.IsDNP() for f in parts.values()),'selected')
    tracks=list(b.GetTracks())
    def ground_via(pad):
        locations={tuple(t.GetPosition()) for t in tracks if isinstance(t,k.PCB_VIA) and t.GetNetname()=='0'}
        for t in tracks:
            if isinstance(t,k.PCB_VIA) or t.GetNetname()!='0' or t.GetLayer()!=k.F_Cu:
                continue
            for x,y in [(t.GetStart(),t.GetEnd()),(t.GetEnd(),t.GetStart())]:
                if pad.HitTest(x) and tuple(y) in locations:
                    return k.ToMM(y)
        raise AssertionError(pad.GetParentFootprint().GetReference())
    for pin,c,limit in [('U1.8','C5',2.54),('U2.8','C6',2.54),('U3.8','C7',2.54),
                        ('U4.8','C17',2.54),('U7.14','C21',2.54),('U6.2','C12',2.54),
                        ('U5.2','C16',5),('U5.3','C4',5)]:
        if parts[pin.split('.')[0]].IsDNP():continue
        a,d,g=pads[pin],pads[c+'.1'],pads[c+'.2']
        assert not parts[c].IsDNP() and g.GetNetname()=='0'
        assert parts[c].GetValue()=={'C12':'4.7u','C16':'4.7u','C4':'10u'}.get(c,'100n')
        distance=math.dist(xy(a),xy(d))
        assert distance<=limit and any(not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.F_Cu
            and t.GetNetname()==a.GetNetname()==d.GetNetname() and t.GetWidth()>=k.FromMM(.5)
            and any(a.HitTest(x) and d.HitTest(y) for x,y in [(t.GetStart(),t.GetEnd()),(t.GetEnd(),t.GetStart())])
            for t in tracks),(pin,c)
        via=math.dist(xy(g),ground_via(g))
        if c in ('C5','C6','C7','C17'):
            span=math.dist(ground_via(g),ground_via(pads[pin.split('.')[0]+'.4']))
            assert span<8
            print(f'  {c} to IC GND via spacing {span:.2f} mm')
        assert via<2.1,(c,via)
        print(f'  {pin} to {c} pad centres {distance:.2f} mm, direct F.Cu, direct GND via {via:.2f} mm')
