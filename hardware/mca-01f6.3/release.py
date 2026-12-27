"""Plot the bare board and per-variant hand assembly drawings."""
from pathlib import Path
import csv, subprocess, re, json, zipfile
import pcbnew as k
from variants import fitted
subprocess.run(["python3","wiring.py"],stdout=open("wiring.txt","w"),check=True)
def plot(*args):
    subprocess.run(['kicad-cli','pcb','export',*args],check=True)
fab=Path('fab')
fab.mkdir(exist_ok=True)
pcb='MCA.kicad_pcb'
plot('gerbers','--no-protel-ext','--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts','-o','fab/',pcb)
plot('drill','--excellon-separate-th','--excellon-units','mm','-o','fab/',pcb)
job=fab/'MCA-job.gbrjob'
j=json.loads(job.read_text())
# KiCad 9.0.2 includes the profile stroke in the bounding box and uses
# internal layer IDs in the job file. Verify against the X2 artwork.
edge=(fab/'MCA-Edge_Cuts.gbr').read_text()
xy=re.findall(r'X(\d+)Y(-\d+)D0[12]',edge)
assert set(xy)=={(x,y) for x in ('50000000','148000000') for y in ('-50000000','-126000000')}
j['GeneralSpecs']['Size']={'X':98,'Y':76}
assert len(j['FilesAttributes'])==8
for item in j['FilesAttributes']:
    data=(fab/item['Path']).read_text()
    assert data.strip().endswith('M02*')
    if 'Copper' in item['FileFunction']:
        fn=re.search(r'%TF.FileFunction,(Copper,[^*]+)',data)[1]
        assert fn==dict(zip(['MCA-'+n+'_Cu.gbr' for n in ('F','In1','In2','B')],['Copper,L1,Top','Copper,L2,Inr','Copper,L3,Inr','Copper,L4,Bot']))[item['Path']]
        item['FileFunction']=fn
job.write_text(json.dumps(j,indent=2)+'\n')
b=k.LoadBoard(pcb)
for kind in ['PTH','NPTH']:
    from collections import Counter
    expected=Counter()
    def hit(p,d):
        x,y=k.ToMM(p)
        expected[round(x,3),round(-y,3),round(k.ToMM(d),3)]+=1
    for p in b.GetPads():
        if p.GetDrillSize().x and (p.GetAttribute()==k.PAD_ATTRIB_NPTH)==(kind=='NPTH'):hit(p.GetPosition(),p.GetDrillSize().x)
    if kind=='PTH':
        for t in b.GetTracks():
            if isinstance(t,k.PCB_VIA):hit(t.GetPosition(),t.GetDrillValue())
    tools={};actual=Counter()
    for line in (fab/f'MCA-{kind}.drl').read_text().splitlines():
        if line.startswith('T') and 'C' in line:
            tool,dia=line.split('C');tools[tool]=float(dia)
        elif line.startswith('T'):size=tools[line]
        elif line.startswith('X'):
            x,y=map(float,line[1:].split('Y'));actual[x,y,size]+=1
    assert actual==expected,(kind,actual-expected,expected-actual)
    print(kind,sum(actual.values()),'drills verified')
with zipfile.ZipFile('F6.3-fabrication.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in [job,*fab.glob('*.gbr'),*fab.glob('*.drl'),Path('fabrication.txt')]:z.write(f,f.name)
rows=list(csv.reader(open('bom.csv')))
for v,count in [('Lite',69),('Full',81)]:
    parts=[r for r in rows[1:] if fitted(r[0],v)]
    assert len(parts)==count
    with open(v+'-BOM.csv','w') as f:csv.writer(f).writerows([r[:5] for r in [rows[0],*parts]])
    subprocess.run(['python3','drawing.py',v],check=True)
    tmp='build/'+v+'.kicad_pcb'
    plot('pdf','--black-and-white','--layers','F.Silkscreen,F.Mask,Edge.Cuts','--mode-single','-o',v+'-assembly.pdf',tmp)
