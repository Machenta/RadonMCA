"""Reject failed ngspice jobs even when the process exits successfully."""
import subprocess

import numpy as np


def run_deck(work, name, timeout=120):
    result = subprocess.run(
        ['ngspice', '-b', name], cwd=work, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, timeout=timeout,
    )
    log = result.stdout
    (work / (name + '.log')).write_text(log)
    if result.returncode or any(msg in log.lower() for msg in
            ('aborted', 'error:', 'simulation interrupted', 'timestep too small')):
        raise RuntimeError(f'{name} failed\n{log[-1000:]}')
    return log


def waveform(work, stem):
    output = work / (stem + '.dat')
    output.unlink(missing_ok=True)
    run_deck(work, stem + '.cir')
    if not output.is_file():
        raise RuntimeError(f'{stem} did not write a new waveform')
    data = np.loadtxt(output, ndmin=2)
    if len(data) < 2 or data.shape[1] < 2 or not np.isfinite(data).all():
        raise ValueError(f'{stem} produced an invalid waveform')
    if np.any(np.diff(data[:, 0]) < 0):
        raise ValueError(f'{stem} axis is out of order')
    return data
