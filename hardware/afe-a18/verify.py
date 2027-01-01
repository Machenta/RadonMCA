"""Cross-check the cable ends, rear connector orientation, carrier pitch and simulation outputs."""
from pathlib import Path
import os,csv,pcbnew as k
os.chdir(Path(__file__).parent)
def pads(file,refs):
 b=k.LoadBoard(file)
 return {(f.GetReference(),int(p.GetNumber())):(p.GetNetname().lstrip('/'),k.ToMM(p.GetPosition()),f.GetLayer()) for f in b.GetFootprints() if f.GetReference() in refs for p in f.Pads()}
head=pads('../afe-a12/carrier/Carrier.kicad_pcb',['X1','X2','W1','W2'])
bnc_board=k.LoadBoard('MCA.kicad_pcb')
assert sorted(p.GetNetname() for p in bnc_board.FindFootprintByReference('J7').Pads())==['0']*4+['TEST']
assert pads('MCA.kicad_pcb',['J7','R24'])['J7',1][0]=='TEST'
main=pads('MCA.kicad_pcb',['J6'])
for i,n in [(1,'ANODE'),(2,'BIAS')]:
 assert main['J6',i][0]==head[f'W{i}',1][0]==head[f'X{i}',1][0]==n
 assert main['J6',i][2]==k.B_Cu and head[f'X{i}',1][2]==k.F_Cu
 assert tuple(head[f'X{i}',1][1])==(98,89.5+5*(i-1))
 assert tuple(main['J6',i][1])==(70,80+2*(i-1))
 print('J6.'+str(i),n,'W'+str(i),'X'+str(i))
for directory in [Path('.'),Path('../afe-a12/carrier')]:
 assert 'ERC messages: 0' in (directory/'erc.txt').read_text()
 drc=(directory/'drc.txt').read_text()
 assert 'Found 0 DRC violations' in drc and 'Found 0 unconnected pads' in drc and 'Found 0 Footprint errors' in drc
for name,count in [('f5',8),('corners',9),('amplifiers',4),('pulses',9),('bench',4),('cable',6)]:
 assert len(list(csv.DictReader(open('results/'+name+'.csv'))))==count
print('Boards, pin maps and result counts checked.')
def records(stem):
 with open('results/'+stem+'.csv') as f:return list(csv.DictReader(f))
board=k.LoadBoard('MCA.kicad_pcb')
assert board.GetCopperLayerCount()==4
assert {f.GetReference() for f in board.GetFootprints() if f.IsDNP()}=={'J8','R27','D1','D2','C22','R25','R26','JP4','R21','R22','C17','C18','C19','C20','C21'}
nets=pads('MCA.kicad_pcb',['R8','R11','R21','R22']+['C'+str(i) for i in [9,12,14,15,16,17,18,19,20,21]])
for orig,extra in zip('R8 R11 C9 C12 C14 C15 C16'.split(),'R21 R22 C17 C18 C19 C20 C21'.split()):
 for pin in (1,2):assert nets[orig,pin][0]==nets[extra,pin][0]
opts=records('options')
assert len(opts)==36 and len({tuple(list(r.values())[:4]) for r in opts})==36
for r in opts:
 if r['phases']:assert 0<int(r['bin_min'])<=int(r['bin_max'])<=1023 and int(r['phases'])==100
 if r['dark_nA']=='2':assert r['status']=='pulse' and float(r['rms_mV'])>0
 if r['dark_nA'] in ['150','500']:assert (r['status']=='pulse')==('A' in r['mode'])
assert sum(int(r['phases'] or 0) for r in opts)==900
assert abs(float(opts[0]['peak_mV'])-546.906)<.01
bench=records('scope')
assert len(bench)==32
for mode in ['base','A','B','C','AB','AC','BC','ABC']:
 rows=[r for r in bench if r['mode']==mode]
 assert [float(r['J7_mV']) for r in rows]==[133.5,267,534,1068]
 gains=[float(r['TP8_mV'])/float(r['J7_mV']) for r in rows]
 assert max(gains)/min(gains)<1.02,(mode,gains)
print('A18 populations, 36 detector cases, 900 Pico phases and 32 injection cases checked.')
from guard import coverage
area,ratio=coverage(board)
print(f'Front GUARD fill {area:.1f} mm². C17 SUM contour at 1 mm: {ratio:.1%} GUARD.')
assert ratio>.80, 'Check front GUARD clearance around C17.1'
# Check the actual saved copper against pad locations, independent of router coordinates.
import math
for u,c in [('U3','C7'),('U4','C8')]:
 a,b=[board.FindFootprintByReference(r).FindPadByNumber(n) for r,n in [(u,'8'),(c,'1')]]
 assert a.GetNetname()==b.GetNetname()=='VDD'
 assert any(t.GetLayer()==k.F_Cu and t.GetNetname()=='VDD' and t.GetWidth()>=500000 and
    any(max(math.dist(k.ToMM(p.GetPosition()),k.ToMM(q)) for p,q in zip(pair,[t.GetStart(),t.GetEnd()]))<.16 for pair in [(a,b),(b,a)])
    for t in board.GetTracks()),(u,c)
for r,val,names in [('R17','330',['OUT','OP']),('R23','1k',['MID','GUARD']),('TP5','GUARD',['GUARD'])]:
 f=board.FindFootprintByReference(r)
 assert f.GetValue()==val and [f.FindPadByNumber(str(i+1)).GetNetname() for i in range(len(names))]==names
windows=[s for s in board.GetDrawings() if s.GetLayer() in (k.F_Mask,k.B_Mask)]
assert len(windows)==4
for s in windows:
 layer=k.F_Cu if s.GetLayer()==k.F_Mask else k.B_Cu
 pour=next(z for z in board.Zones() if z.GetLayer()==layer and z.GetNetname()=='GUARD').GetFilledPolysList(layer)
 for j in range(101):
  x,y=[a+(b-a)*j/100 for a,b in zip(k.ToMM(s.GetStart()),k.ToMM(s.GetEnd()))]
  assert pour.Contains(k.VECTOR2I_MM(x,y))
loops=records('stability')
assert len(loops)==46 and {row['loop'] for row in loops}=={'3A','3B','4A','4B'}
for row in loops:
 assert 60<=float(row['phase_margin_deg'])<180 and float(row['crossover_Hz'])>0 and abs(float(row['output_V'])-2.5)<.02,row
mc=records('tolerance')
assert len(mc)==600 and {int(r['index']) for r in mc}==set(range(600))
for mode in ['base','A','AC']:
 assert sum(r['mode']==mode and 100<float(r['height_mV'])<800 for r in mc)==200
print('A18 VDD bridges, guard mask centerlines, R17/R23, 46 loop screens and 600 sensitivity runs checked.')

# Compare fitted physical boards, BOMs and connector assignments.
for mode in ('Direct','Filtered','Coupled'):
 b=k.LoadBoard(mode+'/MCA.kicad_pcb')
 fitted={f.GetReference() for f in b.GetFootprints() if not f.IsDNP() and not f.GetReference().startswith('H')}
 assert fitted=={r['Ref'] for r in csv.DictReader(open(mode+'/fit.csv'))}
 assert len(fitted&{'R24','R25'})==1 and 'JP4' not in fitted
 assert ('R24' in fitted)==(mode=='Direct')
 assert (fitted&{'J2','J5','J6'})==({'J2','J5','J6'} if mode!='Coupled' else set())
 for ref,names in [('J8',['0','PORT','0']),('R27',['PORT','AUXQ']),('D1',['AUXQ','0']),('D2',['0','AUXQ']),('R25',['BLOCK','SUM']),('C22',['AUXQ','BLOCK']),('R26',['AUXQ','0'])]:
  assert (ref in fitted)==(mode!='Direct')
  f=b.FindFootprintByReference(ref)
  assert [f.FindPadByNumber(str(i+1)).GetNetname() for i in range(len(names))]==names
 assert b.FindFootprintByReference('R26').GetValue()=='10meg'
 assert not any(isinstance(t,k.PCB_VIA) and t.GetNetname() in ['SUM','BLOCK','AUXQ'] for t in b.GetTracks())
 assert len([r for r in records('coupling') if r['assembly']==mode])==12
print('Three board populations, input pins and fitted BOMs checked. No SUM, BLOCK or AUXQ vias.')
