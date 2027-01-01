import re, uuid, pcbnew as k

def protect(board,sch):
    # Make room for a horizontal series diode between J1 and the VIN bus.
    j=next(s for s in sch.splitlines() if '"Reference" "J1"' in s)
    sch=sch.replace(j,j.replace('57.15 ','36.83 ')).replace('77.47 298.45','57.15 298.45').replace('77.47 304.8','57.15 304.8')
    sch=sch.replace('(xy 77.47 290.83)(xy 81.28 290.83)','(xy 74.93 290.83)(xy 81.28 290.83)')
    diode='Diode_SMD:D_SMA'
    uid=str(uuid.uuid5(uuid.NAMESPACE_URL,'radon/A19.2/D3'))
    line=next(s for s in sch.splitlines() if '"Reference" "D1"' in s)
    line=line.replace('76.2 86.36 0','67.31 290.83 270').replace('85.09 84.328','67.31 284.48').replace('85.09 88.392','67.31 297.18').replace('"D1"','"D3"').replace('1N4148','SS14').replace('(dnp yes)','(dnp no)')
    line=re.sub('Diode_THT:[^"]+',diode,line)
    line=re.sub(r'\(uuid [^)]+\)',lambda m:'(uuid '+str(uuid.uuid5(uuid.NAMESPACE_URL,m[0]))+')',line)
    line=re.sub(r'\(uuid [^)]+\)','(uuid '+uid+')',line,count=1)
    sch=sch.replace(j.replace('57.15 ','36.83 '),line+f'''
(wire(pts(xy 57.15 290.83)(xy 59.69 290.83))(stroke(width 0)(type default))(uuid {uuid.uuid4()}))
(global_label "INPUT15"(shape bidirectional)(at 57.15 290.83 90)(effects(font(size 1.55 1.55))(justify left))(uuid {uuid.uuid4()}))
'''+j.replace('57.15 ','36.83 '))
    import os
    fp=k.FootprintLoad(os.environ['KICAD9_FOOTPRINT_DIR']+'/Diode_SMD.pretty','D_SMA')
    fp.SetFPID(k.LIB_ID('Diode_SMD','D_SMA'))
    fp.SetPath(k.KIID_PATH('/ecf651c6-460e-4626-bbb9-1d2acccfdade/'+uid))
    fp.SetReference('D3')
    fp.SetValue('SS14')
    fp.SetPosition(k.VECTOR2I_MM(136,120.5))
    fp.Value().SetVisible(False)
    fp.Reference().SetPosition(k.VECTOR2I_MM(136,123.3))
    from pathlib import Path
    table=Path("fp-lib-table")
    table.write_text(table.read_text().rstrip()[:-1]+'(lib(name "Diode_SMD")(type "KiCad")(uri "${KICAD9_FOOTPRINT_DIR}/Diode_SMD.pretty")(options "")(descr "")))')
    board.Add(fp)
    net=k.NETINFO_ITEM(board,'INPUT15')
    board.Add(net)
    j=board.FindFootprintByReference('J1').FindPadByNumber('1')
    vin=j.GetNet()
    for t in list(board.GetTracks()):
        if t.GetNetname()=='VIN' and max(t.GetStart().x,t.GetEnd().x)>=k.FromMM(136):board.Delete(t)
    j.SetNet(net)
    fp.FindPadByNumber('1').SetNet(vin)
    fp.FindPadByNumber('2').SetNet(net)
    for n,pts in [(net,[(140,111),(140,118.5),(138,120.5)]),(vin,[(134,120.5),(132.4,118.9),(132.4,112.6)])]:
        for a,b in zip(pts,pts[1:]):
            t=k.PCB_TRACK(board)
            t.SetStart(k.VECTOR2I_MM(*a));t.SetEnd(k.VECTOR2I_MM(*b))
            t.SetWidth(k.FromMM(.5));t.SetLayer(k.F_Cu);t.SetNet(n);board.Add(t)
    return sch
