"""KiCad 9. Run with /usr/bin/python3, assertions enabled."""
import csv, math
from pathlib import Path
import pcbnew as k

if not __debug__:
    raise RuntimeError("Enable assertions")
root = Path(__file__).resolve().parents[1]
# Pin order is physical pad 1 onwards. '-' denotes an individually isolated pin.
afe = dict(U1='VDD 0 VIN', U2='ON 0 SET', U3='CSA SUM DIV 0 DIV MID MID VDD',
           U4='SHAPE INV MID 0 FILT NEG OUT VDD', D3='VIN INPUT15',
           J1='INPUT15 0', J2='EXT 0', J4='PULSE 0', J5='ON RAW LIMIT',
           J6='ANODE BIAS', J7='TEST 0', R24='ANODE SUM', JP4='OP PULSE')
mca = dict(U1='P1 CH MID 0 CS1 MOSI SCK VDD', U2='P2 P1 MID2 0 CS2 MOSI SCK VDD',
           U3='REFBUF FB DIV 0 SKIN BUF BUF VDD', U4='DRV2 FB2 DIV 0 MID REST REST VDD',
           U5='0 RAW VDD', U6='- RAW - 0 - VREF - -', U8='KSH 0 SENSE',
           J1='IN 0', J2='ADC 0', J3='0 CLK_IN DATA_IN SEL1 SEL2', J4='PWR 0',
           J6='MON 0', J7='IN 0', D1='DUMP SIG', D2='SIG 0', D3='PROT PWR',
           R27='CLK_IN SCK', R28='DATA_IN MOSI', R29='SEL1 CS1', R30='SEL2 CS2')
carrier = dict(J1='ANODE BIAS',X1='ANODE',X2='BIAS')
def dist(a,b):
    return math.dist(k.ToMM(a.GetPosition()), k.ToMM(b.GetPosition()))
for name, pins, caps in [('A19.3',afe,[(3,7),(4,8)]),('F6.6',mca,[(1,5),(2,6),(3,7),(4,17)]),
                         ('../slcd-c3.1',carrier,[])]:
    folder = root/name
    board = k.LoadBoard(str(folder/('MCA.kicad_pcb' if caps else 'Carrier.kicad_pcb')))
    fp = {f.GetReference():f for f in board.GetFootprints()}
    def pad(ref,n):
        return fp[ref].FindPadByNumber(str(n))
    def net(p):
        return p.GetNetname().lstrip('/')
    print(name)
    for ref,seq in pins.items():
        expected = dict(enumerate(seq.split(),1))
        actual = [p for p in fp[ref].Pads() if p.GetNumber()]
        assert set(expected)=={int(p.GetNumber()) for p in actual}
        for p in actual:
            target = expected[int(p.GetNumber())]
            if target=='-':
                assert net(p).startswith('unconnected-') and sum(net(q)==net(p) for q in board.GetPads())==1
                assert not any(t.GetNetCode()==p.GetNetCode() for t in board.GetTracks())
            else:
                assert net(p)==target,(ref,p.GetNumber(),net(p),target)
    print('  explicit pin checks passed',*pins)
    if not caps:
        assert fp['J1'].IsFlipped()
        continue
    with (folder/'fit.csv').open() as stream:
        fit = list(csv.DictReader(stream))
    for part in fit:
        ref=part['Ref']
        assert fp[ref].GetValue()==part['Value'] and str(fp[ref].GetFPID().GetUniStringLibId())==part['KiCad footprint'],ref
        for item in part['Physical pins'].split():
            n,v=item.split('=')
            assert net(pad(ref,n))==v or (v=='NC' and net(pad(ref,n)).startswith('unconnected-')),ref
    with (root/'Materials.csv').open(encoding='utf-8-sig') as stream:
        materials=[r for r in csv.DictReader(stream) if r['Section']=='Boards']
    listed=[ref for r in materials for ref in r[name].split()]
    assert len(listed)==len(set(listed))
    assert set(listed)=={r['Ref'] for r in fit}|({'JP4'} if pins is afe else set()),set(listed)^{r['Ref'] for r in fit}
    print('  fit map rows',len(fit),'purchase references',len(listed))
    shell=[p for p in fp['J7'].Pads() if p.GetNumber()=='2']
    assert len(shell)==4 and k.ToMM(pad('J7',1).GetDrillSize().x)==1.37
    assert all(k.ToMM(p.GetDrillSize().x)==1.91 for p in shell)
    assert {tuple(round(v,3) for v in k.ToMM(p.GetPosition()-pad('J7',1).GetPosition())) for p in shell}=={(x,y) for x in (-2.39,2.39) for y in (-2.39,2.39)}
    vias=[t for t in board.GetTracks() if isinstance(t,k.PCB_VIA) and net(t)=='0']
    for u,c in caps:
        ic,cap=f'U{u}',f'C{c}'
        a,b,g=pad(ic,8),pad(cap,1),pad(cap,2)
        assert net(a)==net(b)=='VDD' and net(g)=='0' and fp[cap].GetValue()=='100n'
        assert dist(a,b)<=2.5
        via=min(vias,key=lambda t:dist(g,t))
        def linked(x,y):
            return any(t.GetLayer()==k.F_Cu and t.GetNetCode()==x.GetNetCode() and
                       ((x.HitTest(t.GetStart()) and y.HitTest(t.GetEnd())) or
                        (x.HitTest(t.GetEnd()) and y.HitTest(t.GetStart()))) for t in board.GetTracks())
        assert linked(a,b) and linked(g,via)
        print("  one-segment supply and return",linked(a,b),linked(g,via))
        print(f'  {ic} pin 8 to {cap} {dist(a,b):.3f} mm, nearest ground via {dist(g,via):.3f} mm from return')
    for signal in ('SUM','INV','NEG','FB','FB2','SKIN'):
        parts=[t for t in board.GetTracks() if net(t)==signal]
        if parts:
            print(f'  {signal} total branches {sum(k.ToMM(t.GetLength()) for t in parts):.2f} mm, vias {sum(isinstance(t,k.PCB_VIA) for t in parts)}')
