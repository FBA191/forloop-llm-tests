"""Print detection rate overall and per fault category from results/eval_<name>.json."""
import collections, json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((root / 'results' / f'eval_{sys.argv[1]}.json').read_text())
st = collections.Counter(v.get('status') for v in d.values())
print('problems:', dict(st))
tot = collections.Counter(); det = collections.Counter(); mis = 0
for r in d.values():
    if r.get('status') != 'ok': continue
    for m in r['mutants'].values():
        if m['status'] != 'ok': continue
        tot[m['category']] += 1; det[m['category']] += m['detected']; mis += m['misguided']
for c in sorted(tot): print(f'{c:14s} {det[c]:3d}/{tot[c]:3d} = {100*det[c]/tot[c]:5.1f}%')
n = sum(tot.values())
if n: print(f'{"ALL":14s} {sum(det.values()):3d}/{n:3d} = {100*sum(det.values())/n:5.1f}%   misguided tests: {mis}')

ok=[r for r in d.values() if r.get('status')=='ok' and r.get('pass_on_correct',0)>0]
t=sum(len(r['mutants']) for r in ok); k=sum(m['detected'] for r in ok for m in r['mutants'].values())
if t: print(f"only problems whose suite passes on the correct code ({len(ok)}): {k}/{t} = {100*k/t:.1f}%")
