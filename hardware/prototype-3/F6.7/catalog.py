"""Generate a portable visual BOM from the combined purchase list and actual KiCad placements."""
from pathlib import Path
import base64,csv,os,re,json,pcbnew as k
os.chdir(Path(__file__).resolve().parent)
def read(p):
 with open(p,encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def data(p,mime):
 return 'data:'+mime+';base64,'+base64.b64encode(Path(p).read_bytes()).decode()
imgs={p.stem:data(p,'image/png') for p in Path('../../packages').glob('*.png') if p.stem not in ['FU1','FU7']}
boards=['A19.3','F6.7','C3.1']
info={}
for name,source in zip(boards,['../A19.3/MCA.kicad_pcb','MCA.kicad_pcb','../../slcd-c3.1/Carrier.kicad_pcb']):
 b=k.LoadBoard(source)
 off=80 if name=='C3.1' else 50
 def pt(v):return [round(n-off,2) for n in k.ToMM(v)]
 tracks=[pt(t.GetStart())+pt(t.GetEnd())+[round(k.ToMM(t.GetWidth()),2)] for t in b.GetTracks() if t.GetLayer()==k.F_Cu and not isinstance(t,k.PCB_VIA)]
 loc={}
 for f in b.GetFootprints():
  ref=f.GetReference()
  pads=[pt(p.GetPosition())+[round(k.ToMM(p.GetDrillSize().x),2),p.GetNumber(),p.GetNetname().lstrip('/')] for p in f.Pads()]
  x,y=map(lambda a:round((min(a)+max(a))/2,2),zip(*(p[:2] for p in pads)))
  loc[ref]=[x,y,round(f.GetOrientationDegrees()),f.IsFlipped(),pads,f.IsDNP()]
 info[name]=[loc,tracks]
modes={
'OPA2320AIDR':('Dual op-amp','SOIC-8','FU3','Buffers both gain references. U3 also filters the ADC signal. U4 drives the midpoint monitor.'),
'OPA2316IDR':('Low-noise dual op-amp','SOIC-8','FU3','U3 converts detector charge to voltage and buffers the guard. U4 shapes and filters pulses.'),
'MCP6S21-I/SN':('Programmable amplifier','SOIC-8','FU3','Two cascaded stages set analog gain before digitization. The Pico selects each stage over SPI.'),
'REF5025ID':('2.5 V reference','SOIC-8','FU3','Sets the stable voltage divided down to the two gain-stage midpoints.'),
'LM78L05ACZ/LFT4':('5 V regulator','TO-92','FU5','Powers the AFE amplifiers from the protected 15 V input.'),
'MCP1702-3302E/TO':('3.3 V regulator','TO-92','FU5','Provides the local 3.3 V supply from the MCA’s filtered 5 V input.'),
'TL431BCLP':('Adjustable shunt','TO-92','FU5','Sets the photodiode bias source on the AFE and the input clamp rail on the MCA.'),
'60712002241502':('Vertical BNC','Through-hole','FJ7','Calibration input on A19.3 and pulse input on F6.7. The MCA jack shares its signal with J1.'),
'5000':('Red test loop','Through-hole','FTP1','Scope probe anchor. Check the net for each loop before connecting a ground clip.'),
'1N4148':('Signal diode','DO-35','FD1','D1 and D2 limit excursions at the MCA input. The painted band identifies the cathode.'),
'1N5817-T':('Schottky diode','DO-41','FD3','Protects the 5 V MCA input. The band goes toward PROT.'),
'SS14-E3/61T':('Schottky diode','SMA','sma','Protects the 15 V AFE input. The band goes toward VIN.'),
'SLCD-61N5':('Silicon photodiode','Bare die','die','Trial alpha sensor. Confirm lead attachment and leakage before fitting the live detector.'),
'MKS2C032201B00JA00':('220 nF film capacitor','5 mm pitch','FC1','AC couples the input pulse to the analyzer.'),
'B2B-PH-K-S(LF)(SN)':('JST PH header','2 mm pitch','AJ6','Rear sensor cable connector. Pin 1 is the anode and pin 2 is the biased cathode. Neither is ground.'),
'B2P-VH(LF)(SN)':('JST VH header','3.96 mm pitch','FJ4','5 V MCA power input. Pin 1 is positive.'),
'B2B-XH-A(LF)(SN)':('JST XH header','2.50 mm pitch','FJ4','15 V AFE power input. Pin 1 is positive.'),
'M7582-46':('Selector shunt','2.54 mm','shunt','J5 selects internal bias on pins 1–2 or external bias on 2–3. Leave open for first power.')}
roles={}
for b,values in enumerate([{
 'J2':'External bias input','J4':'Pulse output to MCA','J5':'Bias selector','R1':'Sets shunt current','R2 R3':'Bias voltage divider','R4 R5 C4 C5':'Photodiode bias filtering','R6 R7 C6':'Sets the amplifier midpoint','R8 R21 C9':'Charge amplifier feedback','R9 R10 C10 C11':'Calibration charge injection','R11 R22 C12 C13':'Pole-zero compensation','R12 R13 C14':'Active pulse shaping','R14 C15':'Output filtering','R15 R16 C16':'Output stage feedback','R17 R18':'Output isolation and return','R19':'External bias current limiting','R20':'Protects the charge monitor tap','R23':'Guard drive isolation','R24':'Detector input isolation','C1':'Regulator input bypass','C2 C3':'5 V rail filtering','C7 C8':'Op-amp supply bypass','JP4':'Fit only after the standalone AFE checks.'},{
 'J1':'Pulse input','J2':'ADC output to Pico GP26','J6':'Buffered MID monitor','J3':'Pico SPI gain control','R1 R11':'Input protection','R2 R3':'Input DC return and bias','R4 C2':'ADC isolation and charge reservoir','R5 R6 R7 R8':'SPI default states','R9 R10 C3':'Reference divider and smoothing','R12 R15':'Reference buffer isolation','R13 C11':'2.5 V reference output compensation','R14 R16 C13 C18':'Reference buffer feedback','R19':'MID monitor output isolation','R20 C16':'Input supply filtering','R21 R22 R24 R31 C24':'Upper clamp rail regulation and damping','R23':'RAW supply discharge','R27 R28 R29 R30':'SPI line series protection','R32 R33 C25 C26 C27':'Second-order ADC low-pass filter','C4':'Regulator output capacitor','C5 C6 C7 C17 C23':'3.3 V rail bypass','C8 C9 C10 C14 C15':'First gain reference reservoir','C19 C20 C22 C30 C31':'Second gain reference reservoir','C12':'Reference supply filtering','C28':'U6 noise reduction','C29':'U6 high-frequency output bypass'}]):
 for keys,v in values.items():
  for ref in keys.split():roles[boards[b]+ref]=v
changes={r[0]:r[1:3] for r in read('Changes.csv')}
rows=[]
for row in read('Components.csv'):
 section,m,q,desc,a,f,c,price,line,evidence,note,url=row
 refs={b:[r for r in rs.split() if r in info[b][0]] for b,rs in zip(boards,[a,f,c])}
 refs={k:v for k,v in refs.items() if v}
 hints={b:{r:roles.get(b+r,'') for r in rs} for b,rs in refs.items()}
 n=sum(len(v) for v in refs.values())
 state='After checks' if a=='JP4' else 'Hold' if section=='Detector' else 'Alternative' if section=='Optional A' or (section=='Boards' and not n) else 'Fit' if section=='Boards' else section
 if section=='Inventory':title,pkg,pic,role=desc,'1206','FR1' if 'Ω' in desc else 'FC2',note
 elif m in modes:title,pkg,pic,role=modes[m]
 elif m.startswith('TSW'):
  title,pkg,pic,role=m[6]+'-pin header','2.54 mm','FJ3','Through-hole connection for signals or jumpers.'
 elif section in ['Boards','Optional A']:
  iscap=(a or f).startswith('C')
  pkg='1210' if '1210' in desc else '1206'
  pic=('FC3' if pkg=='1210' else 'FC2') if iscap else 'FR1'
  value=desc.split('Ω')[0].strip()+' Ω' if 'Ω' in desc else re.split(r'F\b',desc)[0].replace('u','µ')+'F'
  title=value+(' ceramic' if iscap else ' resistor')
  role='Keep values in labelled strips. Ceramic capacitors typically have no value printed on the body.' if iscap else 'Check resistance before fitting. Similar packages can have very different values.'
  if state=='Alternative':role=note
 elif section=='Harness':
  title,pkg,pic,role=desc,'Cable','wire' if 'lead' in desc else 'plug',note
 else:
  title,pkg,pic,role=m,section,{'Bench':'tools','Delivery':'box','Fabrication':'board'}.get(section,'box'),desc
 if pic=='FU3' or pic=='FU5':group='ICs'
 elif pic in ['FR1','FC1','FC2','FC3']:group='Capacitors' if pic!='FR1' else 'Resistors'
 elif pic in ['FD1','FD3','sma','die']:group='Diodes'
 elif pic in ['AJ6','FJ4','FJ3','FJ7','FTP1','shunt','plug','wire']:group='Connectors'
 else:group='Build & delivery'
 rows.append(dict(m=m,title=title,group=group,pkg=pkg,pic=pic,role=role,refs=refs,hints=hints,q=int(q),fit=n if section=='Boards' else None,price=float(price),cost=float(line),state=state,note=note,evidence=evidence,desc=desc,url=url,change=changes.get(m)))
assert sum(r['fit'] or 0 for r in rows)==148
html=Path('catalog.template').read_text()
for key,val in dict(PARTS=rows,IMAGES=imgs,PCBS=info,CSV=data('Components.csv','text/csv'),CART=data('Mouser-components.csv','text/csv')).items():
 html=html.replace('__'+key+'__',json.dumps(val,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
Path('index.html').write_text(html)
