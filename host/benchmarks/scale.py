"""Measures the host with many saved runs and a month-long history. Linux, release build, standard library only."""
import argparse
import json
import os
from pathlib import Path
import random
import socket
import statistics
import subprocess
import tempfile
import time
import urllib.request

parser = argparse.ArgumentParser()
parser.add_argument('--binary', default=Path(__file__).resolve().parents[1] / 'target/release/radon-host')
parser.add_argument('--runs', type=int, default=2000)
parser.add_argument('--days', type=int, default=30)
parser.add_argument('--folder', default='/var/tmp', help='Where the synthetic data goes. Avoid a small RAM disk.')
args = parser.parse_args()
random.seed(1)


def get(path, **headers):
    request = urllib.request.Request(f'http://{address}{path}', headers=headers)
    start = time.perf_counter()
    with urllib.request.urlopen(request, timeout=60) as r:
        body = r.read()
        return (time.perf_counter() - start) * 1000, body, r.headers


def cpu():
    fields = Path(f'/proc/{host.pid}/stat').read_text().rsplit(')', 1)[1].split()
    return (int(fields[11]) + int(fields[12])) * 1000 / os.sysconf('SC_CLK_TCK')


def run(number, minutes, bins):
    return dict(id=f'000000aa-{number}', name=f'Cellar {number}', notes='', tags=['cellar'], series=None,
                calibration=None, source='Pico (ttyACM0)', started_ms=1700000000000 + number * 3600000, boot=0xaa,
                seq=minutes * 60, run=number, running=False, complete=True, preset='real', target=minutes * 60,
                gain=1, elapsed_us=minutes * 60000000, live_us=minutes * 59900000, accepted=sum(bins), rejected=0,
                restarts=0, bins=bins)


with tempfile.TemporaryDirectory(dir=args.folder) as folder:
    data = Path(folder)
    for n in range(1, args.runs + 1):
        (data / f'000000aa-{n}.json').write_text(json.dumps(run(n, 60, [random.randrange(200) for _ in range(1024)])))
    # Ten counts a minute, spread over the spectrum.
    bins, minutes = [0] * 1024, args.days * 1440
    with open(data / '000000aa-0.history', 'w') as f:
        for m in range(1, minutes + 1):
            counts = sorted(random.sample(range(1024), 10))
            for c in counts:
                bins[c] += 1
            f.write(json.dumps(dict(end_us=m * 60000000, live_us=m * 59900000, counts=[[c, 1] for c in counts]),
                               separators=(',', ':')) + '\n')
    (data / '000000aa-0.json').write_text(json.dumps(run(0, minutes, bins)))

    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        address = '127.0.0.1:%d' % s.getsockname()[1]
    host = subprocess.Popen([args.binary, '--low-resource', '--listen', address, '--port', '/dev/none', '--data', folder],
                            stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                get('/api/info')
                break
            except OSError:
                time.sleep(.1)
        pages = {'runs': '/api/runs', 'runs with ranges': '/api/runs?ranges=451-529,435-450,530-545',
                 'history': '/api/runs/000000aa-0/history?ranges=451-529,435-450,530-545'}
        for name, path in pages.items():
            first = get(path)[0]
            before = cpu()
            times = [get(path)[0] for _ in range(10)]
            used = (cpu() - before) / 10
            size = len(get(path, **{'Accept-Encoding': 'gzip'})[1])
            print(json.dumps(dict(page=name, first_ms=round(first, 1), median_ms=round(statistics.median(times), 1),
                                  cpu_ms=round(used, 1), bytes=size)))
        page = get('/')[1].decode()
        assets = [p for p in page.split('"') if p.startswith('/assets/')]
        sizes = [len(get(p, **{'Accept-Encoding': 'gzip'})[1]) for p in assets]
        print(json.dumps(dict(page='first visit, scripts and styles', files=len(assets), bytes=sum(sizes))))
        peak = next(l for l in Path(f'/proc/{host.pid}/status').read_text().splitlines() if l.startswith('VmHWM:'))
        print(json.dumps(dict(peak_mib=round(int(peak.split()[1]) / 1024, 1))))
    finally:
        host.terminate()
        host.wait(timeout=10)
