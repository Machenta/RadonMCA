import csv, hashlib, os, re, subprocess, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
work=Path("build")
work.mkdir(exist_ok=True)
def prepare():
    for code,lib,digest in [
        ('SBOM885','opa316.lib','7e2386c7511a86734e45c3bd4477ae9f8d2d0564109b995a20e363544262c130')]:
        z=work/(code+'.zip')
        if not z.exists():
            subprocess.run(['curl','-fsSL','https://www.ti.com/lit/zip/'+code,'-o',str(z)],check=True)
        if hashlib.sha256(z.read_bytes()).hexdigest()!=digest:
            raise ValueError('TI model archive changed. Review before updating hash.')
        path=Path(zipfile.ZipFile(z).extract(lib,work))
        # PSpice T_ABS=-273.15 does not silence these resistors in ngspice.
        raw=path.read_text()
        assert re.search(r'(?im)^\.model\s+R_NOISELESS.*T_ABS\s*=\s*-273.15',raw)
        patched,count=re.subn(r'(?im)^R[^\n]*?[ \t]R_NOISELESS\s+[^\n]+$',lambda m:m[0].rstrip()+' noisy=0',raw)
        assert count>0
        (work/('quiet_'+lib)).write_text(patched)
    (work/'.spiceinit').write_text('set ngbehavior=ps\n')
