"""Run from any directory. Requires ngspice and the local TI macro-model."""
from pathlib import Path
import tempfile, subprocess, sys
base = Path(__file__).resolve().parent
model = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base.parents[1]/'mca-01f6.3/build/opa316.lib'
print('Model',model.name,model.read_text(errors='replace').splitlines()[0])
for net, count in [('MID',4),('MID2',2)]:
    for fraction in (1,0.5):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/".spiceinit").write_text("set ngbehavior=ps\n")
            deck = Path(d)/'zin.cir'
            deck.write_text(f"""F6.6 U3A or U4A reference source, unloaded, AC current injection at PGA reference
.include "{model}"
Vdd vdd 0 3.3
Vref ref 0 2.5
R9 ref div 5.11k
R10 div 0 10k
C3 div 0 10u
Xbuffer div fb vdd 0 drv OPA316
Riso drv mid 1
Rsense mid fb 10k
Cfb fb drv 220n
Cbank mid 0 {22*count*fraction}u
Chf mid 0 100n
Itest 0 mid DC 0 AC 1
.nodeset v(mid)=1.655 v(drv)=1.655 v(fb)=1.655 v(div)=1.655
.temp 25
.control
op
wrdata op.dat v(div) v(fb) v(drv) v(mid)
ac dec 100 1 10Meg
wrdata z.dat mag(v(mid))
.endc
.end
""")
            result = subprocess.run(['ngspice','-b',deck.name],cwd=d,capture_output=True,text=True)
            data = Path(d)/'z.dat'
            if not data.exists(): raise RuntimeError(result.stdout+result.stderr)
            op = list(map(float,(Path(d)/"op.dat").read_text().split()))[1::2]
            assert result.returncode==0 and len(op)==4 and all(1.65<v<1.66 for v in op), (result.stderr, op)
            print("  DC divider, feedback, drive and pin (V)", *op)
            rows = [tuple(map(float,line.split())) for line in data.read_text().splitlines()]
            assert len(rows)==701 and rows[-1][0]==1e7
            high = [f for f,z in rows if z>0.1]
            peak,zmax=max(rows,key=lambda pair:pair[1])
            print(f'{net} bank {count*22*fraction:g} uF, peak {zmax:.3f} ohm at {peak:g} Hz, above 0.1 ohm {min(high):g} to {max(high):g} Hz' if high else f'{net} within target')
            print('  ', ' '.join(f'{f:g}Hz={z:.4g}' for f,z in rows[::100]))
