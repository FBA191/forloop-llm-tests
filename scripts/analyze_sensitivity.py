"""Sensitivity analyses for the 2x2 design (stdlib only).
S1: only units whose problem compiled and ran on the correct code (status ok) in BOTH compared runs (validity removed from the contrast).
S2: problem-level: per problem kill rate over its valid mutants, paired exact sign test over problems valid in both runs.
S3: per-mutant-type kill rates for each run (all valid mutants; invalid-problem units count as not killed).
Writes results/analysis_sensitivity.json."""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'scripts'))
from analyze_mcnemar import RUNS, binom_two_sided, wilson, holm
filt = json.loads((root / 'results' / 'filter_results.json').read_text())
units = []
for k, v in sorted(filt.items()):
    if k.startswith('mutant:') and v == 'FAIL':
        pid, mut = k[7:].split('/'); cat = json.loads((root / 'mutants' / pid / mut / 'meta.json').read_text())['category']
        units.append((pid, mut, cat))
ev = {k: json.loads((root / 'results' / f'eval_{n}.json').read_text()) for k, n in RUNS.items()}
def ok(run, pid): return ev[run].get(pid, {}).get('status') == 'ok'
def val(run, pid, mut):
    m = ev[run][pid]['mutants'].get(mut)
    return None if m is None or m['status'] != 'ok' else int(m['detected'])
C = {'RQ1 general': (('general','generic'),('general','loop')), 'RQ1 coder': (('coder','generic'),('coder','loop')),
     'RQ2 generic prompt': (('general','generic'),('coder','generic')), 'RQ2 loop prompt': (('general','loop'),('coder','loop'))}
out = {'S1': {}, 'S2': {}, 'S3': {}}
ps = []
for n, (a, b) in C.items():
    both = oa = ob = no = 0; prob = set()
    for pid, mut, _ in units:
        if not (ok(a, pid) and ok(b, pid)): continue
        x, y = val(a, pid, mut), val(b, pid, mut)
        if x is None or y is None: continue
        prob.add(pid)
        if x and y: both += 1
        elif not x and not y: no += 1
        elif y: ob += 1
        else: oa += 1
    N = both + no + oa + ob; ka = both + oa; kb = both + ob
    p = binom_two_sided(min(oa, ob), oa + ob); ps.append(p)
    out['S1'][n] = dict(problems=len(prob), units=N, rate_a=ka/N, rate_b=kb/N, only_a=oa, only_b=ob, p_exact=p, ci_a=wilson(ka,N), ci_b=wilson(kb,N))
for (n, r), ph in zip(out['S1'].items(), holm(ps)): r['p_holm_over_4'] = ph
ps = []
for n, (a, b) in C.items():
    pa = {}; 
    for pid, mut, _ in units:
        if not (ok(a, pid) and ok(b, pid)): continue
        x, y = val(a, pid, mut), val(b, pid, mut)
        if x is None or y is None: continue
        d = pa.setdefault(pid, [0, 0, 0]); d[0] += x; d[1] += y; d[2] += 1
    up = dn = tie = 0; md = 0
    for pid, (ka, kb, N) in pa.items():
        diff = kb/N - ka/N; md += diff
        if diff > 0: up += 1
        elif diff < 0: dn += 1
        else: tie += 1
    p = binom_two_sided(min(up, dn), up + dn); ps.append(p)
    out['S2'][n] = dict(problems=len(pa), b_higher=up, a_higher=dn, ties=tie, mean_rate_diff=md/len(pa), p_exact=p)
for (n, r), ph in zip(out['S2'].items(), holm(ps)): r['p_holm_over_4'] = ph
cats = sorted({c for *_, c in units})
for run in RUNS:
    row = {}
    for c in cats:
        us = [(p, m) for p, m, cc in units if cc == c]
        k = sum(1 for p, m in us if ok(run, p) and val(run, p, m) == 1)
        row[c] = dict(killed=k, n=len(us), rate=k/len(us), ci=wilson(k, len(us)))
    out['S3']['/'.join(run)] = row
(root / 'results' / 'analysis_sensitivity.json').write_text(json.dumps(out, indent=1))
print('S1 both-compiled'); [print(f" {n}: {r['problems']} problems, {r['units']} units  {r['rate_a']:.3f}->{r['rate_b']:.3f}  only_a={r['only_a']} only_b={r['only_b']} Holm={r['p_holm_over_4']:.4f}") for n, r in out['S1'].items()]
print('S2 problem-level'); [print(f" {n}: {r['problems']} problems  b_higher={r['b_higher']} a_higher={r['a_higher']} ties={r['ties']} meanDiff={r['mean_rate_diff']:+.3f} Holm={r['p_holm_over_4']:.4f}") for n, r in out['S2'].items()]
print('S3 by type (kill rate, n)')
for run, row in out['S3'].items(): print(' ', run, {c: f"{r['rate']:.2f}/{r['n']}" for c, r in row.items()})
