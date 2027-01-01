"""Linux release host benchmark. Requires psutil and websocket-client."""
import argparse
import concurrent.futures
import json
import math
import os
from pathlib import Path
import pty
import socket
import subprocess
import tempfile
import time
import tty
import urllib.request
import zlib

import psutil
import websocket

clock = time.perf_counter
binary = Path(__file__).resolve().parents[1] / 'target/release/radon-host'


def trial(mode, hz, clients, duration, repeat, pause=False):
    # A virtual Pico emits one cumulative full histogram per detector second.
    total = hz * duration
    master, slave = pty.openpty()
    tty.setraw(slave)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        address = '127.0.0.1:%d' % sock.getsockname()[1]
    command = [str(binary), '--listen', address, '--port', os.ttyname(slave)]
    if mode != 'default-all':
        command = ['taskset', '-c', str(min(os.sched_getaffinity(0))), *command]
    if mode == 'low-one':
        command.append('--low-resource')
    with tempfile.TemporaryDirectory() as folder:
        proc = subprocess.Popen(command + ['--data', folder], stderr=subprocess.PIPE, text=True)
        try:
            while True:
                line = proc.stderr.readline()
                if not line or 'Waiting for detector' in line:
                    raise RuntimeError(line or 'startup failed')
                if 'Connected to Pico' in line:
                    break
            host = psutil.Process(proc.pid)
            idle = host.num_threads()
            inputs, sent = {}, {}

            def reader(ws):
                latencies = []
                last = 0
                while last < total:
                    live = json.loads(ws.recv())
                    assert not live['storage_error']
                    run = live['run']
                    if not run or run['seq'] == last:
                        continue
                    seq = run['seq']
                    latencies.append((clock() - sent[seq]) * 1000)
                    assert seq > last and run['bins'] == inputs[seq] and run['accepted'] == seq * 10000
                    last = seq
                return latencies

            def browse():
                for i in range(duration * 2):
                    time.sleep(max(0, start + (i + .5) / 2 - clock()))
                    with urllib.request.urlopen('http://' + address + '/api/runs', timeout=3) as r:
                        assert isinstance(json.load(r), list)

            sockets = [websocket.create_connection('ws://' + address + '/ws', timeout=8)
                       for _ in range(clients)]
            with concurrent.futures.ThreadPoolExecutor(max_workers=clients+1) as pool:
                tasks = [pool.submit(reader, ws) for ws in sockets]
                bins = [0] * 1024
                cpu = sum(host.cpu_times()[:2])
                start = clock()
                browse_task = None if pause else pool.submit(browse)
                peak = idle
                for seq in range(1, total+1):
                    bins = [n+9+int((i+seq) % 1024 < 784) for i,n in enumerate(bins)]
                    inputs[seq] = bins
                    record = dict(boot=1, seq=seq, run=1, running=seq<total, complete=seq==total,
                                  gain=1, preset='real', target=total, elapsed_us=seq*1000000,
                                  live_us=seq*960000, accepted=sum(bins), rejected=0, restarts=0, bins=bins)
                    raw = json.dumps(record, separators=(',', ':')).encode()
                    packet = b'RMCA1 %08x ' % zlib.crc32(raw) + raw + b'\n'
                    time.sleep(max(0, start + seq/hz - clock()))
                    if pause and seq == 3:
                        host.suspend()
                    if pause and 3 <= seq <= 5:
                        # Detector keeps accumulating but three transmissions never arrive.
                        continue
                    if pause and seq == 6:
                        host.resume()
                    sent[seq] = clock()
                    assert os.write(master, packet) == len(packet)
                    peak = max(peak, host.num_threads())
                times = sorted(t for task in tasks for t in task.result())
                if browse_task:
                    browse_task.result()
                if pause:
                    assert len(times) == (total-3)*clients
            elapsed = clock() - start
            used = sum(host.cpu_times()[:2]) - cpu
            for ws in sockets:
                ws.shutdown()
            rss = int(next(l for l in Path(f'/proc/{proc.pid}/status').read_text().splitlines()
                           if l.startswith('VmHWM:')).split()[1])
            proc.terminate()
            assert proc.wait(timeout=5) == 0
            saved = json.loads((Path(folder) / '00000001-1.json').read_text())
            assert saved['complete'] and saved['bins'] == bins and saved['accepted'] == total*10000
            return dict(repeat=repeat, mode=mode, hz=hz, clients=clients, seconds=duration,
                        cpu_pct=round(100*used/elapsed,3), peak_kib=rss, idle_threads=idle,
                        peak_threads=peak, p95_ms=round(times[math.ceil(.95*len(times))-1],3),
                        updates=len(times), expected_updates=len(sent)*clients, saved=saved['accepted'])
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            os.close(master)
            os.close(slave)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seconds', type=int, default=12)
    parser.add_argument('--repeat', type=int, default=2)
    parser.add_argument('--pause', action='store_true', help='Run the separate three-second stall check')
    args = parser.parse_args()
    if args.pause:
        print(json.dumps(trial('low-one', 1, 1, 8, 1, pause=True)))
        raise SystemExit
    modes = ['default-all', 'default-one', 'low-one']
    for i in range(args.repeat):
        for hz, clients in [(1, 1), (20, 8)]:
            for mode in modes[::1 if i%2 == 0 else -1]:
                print(json.dumps(trial(mode, hz, clients, args.seconds, i+1)), flush=True)
