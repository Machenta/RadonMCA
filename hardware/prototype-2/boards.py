"""Generate purchasing variants from the reviewed layouts with KiCad 9."""
import csv, os, re, shutil, subprocess, zipfile
from pathlib import Path
import pcbnew as k
from protection import protect

init=k.BOARD()
cache={}
root = Path(__file__).resolve().parent
lib = Path(os.environ['KICAD9_FOOTPRINT_DIR'])
bnc = 'BNC_Amphenol_112404'
original = 'BNC_TEConnectivity_1478204_Vertical'
for afe in [True,False]:
    base=root.parent/('afe-a19' if afe else 'mca-01f6.3')
    src=base if afe else base/'assemblies/Full'
    rev='A19.2' if afe else 'F6.5'
    old='A19' if afe else 'F6.3'
    out=root/rev
    out.mkdir(exist_ok=True)
    os.chdir(out)
    for name in ['MCA.kicad_pro','MCA.kicad_sym','sym-lib-table','fp-lib-table']:
        shutil.copy(src/name,name)
    shutil.copytree(src/'Local.pretty','Local.pretty',dirs_exist_ok=True)
    mod=(lib/'Connector_Coaxial.pretty'/(original+'.kicad_mod')).read_text()
    mod=mod.split('\n\t(model ')[0]+'\n)\n'
    mod=re.sub(r'\(descr ".*?"\)','(descr "Amphenol RF 112404, https://www.amphenolrf.com/assets/file/4065785585")',mod)
    mod=re.sub(r'(?<=[ (\-])5\.5(?=[ )])','6.0',mod).replace('(end 4.8 0)','(end 5.5 0)')
    mod=mod.replace(original,bnc).replace('(drill 1.27)','(drill 1.3)').replace('(drill 1.524)','(drill 1.5)')
    # Scale the four silkscreen arcs out to radius 5.70 mm.
    mod=re.sub(r'\((?:start|mid|end) (-?\d+\.\d+) (-?\d+\.\d+)\)',lambda m:m[0] if abs(float(m[1]))==6 else '('+m[0][1:].split()[0]+' '+ ' '.join(str(round(float(x)*5.70/5.0621,5)) for x in m.groups())+')',mod)
    (Path('Local.pretty')/(bnc+'.kicad_mod')).write_text(mod)
    changes={'J7':'Local:'+bnc}
    tp='TestPoint_Keystone_5000-5004_Miniature'
    custom=tp+'_1.02mm'
    tpmod=(lib/'TestPoint.pretty'/(tp+'.kicad_mod')).read_text()
    tpmod=tpmod.replace('(drill 1)','(drill 1.02)').replace('"'+tp+'"','"'+custom+'"')
    (Path('Local.pretty')/(custom+'.kicad_mod')).write_text(tpmod)
    changes.update({'TP'+str(i):'Local:'+custom for i in range(1,11)})
    if afe:
        changes.update(R8='Resistor_SMD:R_1210_3225Metric_Pad1.30x2.65mm_HandSolder')
    sch=(src/'MCA.kicad_sch').read_text().replace(old,rev)
    for fp in changes.values():
        a,d=fp.split(":")
        if fp not in cache:cache[fp]=k.FootprintLoad("Local.pretty" if a=="Local" else str(lib/(a+".pretty")),d)
    board=k.LoadBoard(str(src/'MCA.kicad_pcb'))
    def pinmap():
        return sorted((f.GetReference(),p.GetNumber(),p.GetNetname()) for f in board.GetFootprints() for p in f.Pads())
    before=pinmap()
    for ref,fp in changes.items():
        a,d=fp.split(':')
        prev=board.FindFootprintByReference(ref)
        new=cache[fp].Duplicate()
        new.SetFPID(k.LIB_ID(a,d))
        new.SetReference(ref)
        new.SetValue(prev.GetValue())
        new.SetPosition(prev.GetPosition())
        new.SetOrientation(prev.GetOrientation())
        new.SetPath(prev.GetPath())
        new.Value().SetVisible(False)
        t=new.Reference()
        t.SetTextSize(k.VECTOR2I_MM(.85,.85))
        t.SetTextThickness(k.FromMM(.14))
        if ref=='J7' or ref.startswith('TP'):t.SetPosition(prev.Reference().GetPosition())
        nets={p.GetNumber():p.GetNetCode() for p in prev.Pads()}
        board.Delete(prev)
        board.Add(new)
        for p in new.Pads():p.SetNetCode(nets[p.GetNumber()])
        sch,n=re.subn(r'(\(property "Reference" "'+ref+r'".*?\(property "Footprint" ")[^"]+',r'\g<1>'+fp,sch)
        assert n==1
    assert pinmap()==before
    if afe:sch=protect(board,sch)
    board.GetTitleBlock().SetRevision(rev)
    board.GetTitleBlock().SetTitle(board.GetTitleBlock().GetTitle().replace(old,rev))
    for obj in board.GetDrawings():
        if isinstance(obj,k.PCB_TEXT):obj.SetText(obj.GetText().replace(old,rev))
    k.ZONE_FILLER(board).Fill(board.Zones())
    k.SaveBoard('MCA.kicad_pcb',board)
    Path('MCA.kicad_sch').write_text(sch)
    rows=list(csv.reader(open(src/'fit.csv' if afe else base/'Full-Active-BOM.csv')))
    if afe:
        next(r for r in rows if r[0]=='J1')[3]='1=INPUT15 2=0'
        rows.append(['D3','SS14','Diode_SMD:D_SMA','1=VIN 2=INPUT15','Band towards protected VIN'])
    assert {r[0] for r in rows[1:]} == {f.GetReference() for f in board.GetFootprints()
        if not f.IsDNP() and not f.GetReference().startswith('H')}
    with open('fit.csv','w') as f:
        writer=csv.writer(f)
        for row in rows:
            ref=row[0]
            if ref in changes:
                row[2]=changes[ref]
                if not ref.startswith('TP'):row[-1]+=' '+{'J7':'Amphenol RF 112404','R8':'Vishay CRMA1210AF18M0FKEF'}[ref]
            if afe and ref=='C9':row[-1]='Walsin 1206N3R3C202CT, 3.3 pF C0G +/-0.25 pF. Measure installed response.'
            if ref=='J7':row[-1]='Amphenol RF 112404, 6.35 mm square, centre 1.30 mm, shell 1.50 mm. Confirm fit.'
            if ref.startswith('TP'):row[-1]='Keystone 5000 red, 1.02 mm finished hole'
            writer.writerow(row)
    def cli(*args):
        subprocess.run(['kicad-cli',*args],check=True)
    cli('pcb','drc','--schematic-parity','--all-track-errors','--exit-code-violations','-o','drc.txt','MCA.kicad_pcb')
    cli('sch','erc','--exit-code-violations','-o','erc.txt','MCA.kicad_sch')
    cli('sch','export','pdf','-o','MCA.pdf','MCA.kicad_sch')
    layers='F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts'+(',B.Silkscreen' if afe else '')
    cli('pcb','export','gerbers','--no-protel-ext','--layers',layers,'-o','fab/','MCA.kicad_pcb')
    cli('pcb','export','drill','--excellon-separate-th','--excellon-units','mm','-o','fab/','MCA.kicad_pcb')
    tools={}
    drills={}
    for line in Path('fab/MCA-PTH.drl').read_text().splitlines():
        if line.startswith('T') and 'C' in line:
            tool,size=line.split('C')
            tools[tool]=float(size)
        elif line.startswith('T'):size=tools[line]
        elif line.startswith('X'):
            x,y=map(float,line[1:].split('Y'))
            drills[x,-y]=size
    for ref in changes:
        if ref.startswith('TP') or ref=='J7':
            for p in board.FindFootprintByReference(ref).Pads():
                wanted=1.02 if ref.startswith('TP') else (1.3 if p.GetNumber()=='1' else 1.5)
                assert drills[tuple(round(v,3) for v in k.ToMM(p.GetPosition()))]==wanted
    files=sorted(p for p in Path('fab').iterdir() if p.suffix in ('.gbr','.drl'))
    assert len(files)==(11 if afe else 10)
    with zipfile.ZipFile(rev+'-candidate.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.name)
    audit=((root.parent/'afe-a18' if afe else base)/'connectivity.py').read_text()
    audit=re.sub("^archive = .*","archive = Path('"+rev+"-candidate.zip')",audit,flags=re.M)
    Path('connectivity.py').write_text(audit.replace('A18 bare-board','A19.2 bare-board').replace('archive.parent/',"Path('fab')/").replace(old+' bare-board',rev+' bare-board'))
    subprocess.run(['/usr/bin/python3','connectivity.py'],stdout=open('connectivity.txt','w'),check=True)
