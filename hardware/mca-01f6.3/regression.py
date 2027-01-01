"""Cross-check each simulated population against its assembly BOM and shape response."""
from pathlib import Path
import math, csv
assert __debug__
times = (.5, 1, 2, 5, 10, 20)
# Rounded nominal simulation fingerprints. These are regression checks, not specifications.
targets = {
    'Active': (.374,.617,.857,1.001,.997,.994),
    'Wide': (.960,.986,.992,.994,.994,.993),
    'Hybrid': (.290,.507,.756,.956,.985,.991),
    'Damped': (.389,.618,.831,.969,.988,.992),
}
with open('results/regression.csv','w') as file:
    report = csv.writer(file)
    report.writerow(['assembly','mode','cases','overrange_count',*[f'mean_ratio_{t}us' for t in times]])
    for variant in ('Full','Lite'):
        cases = None
        for mode, target in targets.items():
            sub = '' if mode == 'Active' else mode
            rows = list(csv.DictReader(open(Path('results')/sub/variant/'summary.csv')))
            ids = {r['case'] for r in rows}
            assert len(ids)==len(rows)==142 and (cases is None or ids==cases)
            cases = ids
            bom = {r['Ref']:r['Value'] for r in csv.DictReader(open(f'{variant}-{mode}-BOM.csv'))}
            ratios = {t:[] for t in times}
            for r in rows:
                name = r['case']
                assert name.startswith(variant+'_')
                deck = (Path('build')/sub/(name+'.cir')).read_text().splitlines()
                for ref in ('C2','C25','C26','C27','R32','R33','R4'):
                    values = [line.split()[3] for line in deck if line.startswith(ref+' ')]
                    want = bom.get(ref)
                    assert values == ([] if want is None else ['30m' if want=='0' else want]), (name,ref,values,want)
                kind = name.split('_')[1]
                assert all(math.isfinite(float(x)) for k,x in r.items() if k!='case' and x)
                assert 1.60 < float(r['baseline_v']) < 1.70
                assert int(r['overrange']) == (kind=='overload' or kind.startswith('A9') and r['gain']=='4')
                if kind=='shape':
                    t = float(r['input_peak_us'])
                    ratio = float(r['ratio'])
                    expected = target[times.index(t)]
                    # The widest response resolves gain-dependent PGA bandwidth on 0.5 us pulses.
                    if mode == "Wide" and t == .5:
                        expected = {5:.936, 8:.944, 10:.936, 32:.936, 128:.936}.get(int(r["gain"]),.959)
                    assert abs(ratio-expected)<.012, (mode,name,ratio)
                    ratios[t].append(ratio)
            report.writerow([variant,mode,len(ids),sum(int(r['overrange']) for r in rows),
                             *[round(sum(x)/len(x),5) for x in ratios.values()]])
print('All 1,136 transient cases checked against eight BOMs.')
