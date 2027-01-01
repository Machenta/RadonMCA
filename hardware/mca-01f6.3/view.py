import csv,pcbnew as k
from pathlib import Path
from variants import fitted
board=k.LoadBoard('MCA.kicad_pcb')
def make(v):
    rows=list(csv.DictReader(open('results/'+v+'/summary.csv')))
    def pulse(g):
        return next(r for r in rows if 'A9D' in r['case'] and int(r['gain'])==g)
    svg='<svg viewBox="0 0 980 760" style="width:100%;display:block;background:#103838;border-radius:10px">'
    for fp in board.GetFootprints():
        ref=fp.GetReference()
        box=fp.GetBoundingBox(False,False)
        x,y=k.ToMM(box.GetCenter());x=(x-50)*10;y=(y-50)*10
        w,h=k.ToMM(box.GetSize());w=w*10-3;h=h*10-3
        if ref.startswith('H'):
            svg+=f'<circle cx="{x}" cy="{y}" r="16" fill="#ebf0ec"/>'
            continue
        fit=fitted(ref,v)
        color=('#66edc6' if fitted(ref,'Full') and fitted(ref,'Lite') else '#ffc261') if fit else '#285151'
        svg+=f'<g><title>{ref} · {fp.GetValue()} · {"Fit" if fit else "Omit"}</title><rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="5" fill="{color}"/><text x="{x}" y="{y+4}" fill="{"#103838" if fit else "#abd0cb"}" text-anchor="middle" font-size="12" font-weight="bold">{ref}</text></g>'
    svg+='<text x="96" y="52" font-size="23" fill="white" letter-spacing="3">MCA-01 F6.3   /   '+v.upper()+'</text></svg>'
    chart='<svg viewBox="0 0 580 120" style="width:100%;display:block">'
    for g,col in [(4,'#ba441f'),(2,'#047268')]:
        pts=list(csv.reader(open('results/'+v+'/'+pulse(g)['case']+'.csv')))[1:]
        path=' '.join(f'{float(t)*6:.1f},{106-(float(u)-float(pulse(g)["baseline_v"]))*60:.2f}' for t,a,u in pts[::4])
        chart+=f'<polyline points="{path}" stroke="{col}" stroke-width="2.4" fill="none"/>'
    chart+='</svg>'
    return f'<section id="{v}">{svg}<p><b style="color:#047268">×2 &nbsp; {float(pulse(2)["height_v"]):.3f} V</b> &nbsp; <b style="color:#ba441f">×4 &nbsp; clips</b> &nbsp; · &nbsp; A9-D simulation, 0–90 µs above baseline</p>{chart}</section>'
Path('assembly.html').write_text('''<!doctype html><meta charset="utf-8"><title>MCA-01 F6.3 • Assembly</title>
<style>body{margin:12px auto;max-width:660px;padding:0 12px;color:#163438;background:#f4f6f2;font:14px system-ui}header{display:flex;align-items:center;gap:8px}strong{margin-right:auto;font-size:18px}button{color:#103838;background:#dde7e0;border:none;border-radius:6px;padding:8px 18px;font-weight:bold;cursor:pointer}body[data-v=Lite] #Full,body[data-v=Full] #Lite{display:none}body[data-v=Lite] #l,body[data-v=Full] #f{background:#103838;color:white}p{margin:10px 0}</style>
<body data-v="Lite"><header><strong>Shared PCB · top view</strong><button id=l onclick="document.body.dataset.v='Lite'">Lite</button><button id=f onclick="document.body.dataset.v='Full'">Full</button></header>
<p><b>Filter assembly · Active shown.</b> Fit R32 and R33 at 1.5 kΩ, then C26 and C27 before C25. For Wide, remove C25 first, then C26 and C27 before fitting both 0 Ω links. Never power a mixed population.</p><p>Mint = common &nbsp; · &nbsp; Gold = variant only &nbsp; · &nbsp; Dim = omit &nbsp; · &nbsp; 98 × 76 mm</p>'''+make('Lite')+make('Full'))
