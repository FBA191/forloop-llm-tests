"""Strict (CI-like) rule on the main data set (55 problems, 242 mutants; no 075, no COND_OP). stdlib only.
usage: python scripts/analyze_strict_ci.py [--tag _rep2] -> results/analysis_strict_ci[_rep2].json
A problem counts only if its suite compiles AND every test passes on the correct code (otherwise its mutants are not killed).
Same exact McNemar + Holm as analyze_mcnemar.py. Also a problem-level check (unit = problem, value = kill rate of its mutants under the strict rule, paired exact sign test with ties dropped, Holm over the 4 contrasts)."""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'scripts'))
from analyze_mcnemar import RUNS, binom_two_sided, wilson, holm
filt = json.loads((root / 'results' / 'filter_results.json').read_text())
units = []
for k, v in sorted(filt.items()):
    if k.startswith('mutant:') and v == 'FAIL':
        pid, mut = k[7:].split('/'); cat = json.loads((root / 'mutants' / pid / mut / 'meta.json').read_text())['category']
        if pid == '075' or cat == 'COND_OP': continue
        units.append((pid, mut))
ev = {k: json.loads((root / 'results' / f'eval_{n}.json').read_text()) for k, n in RUNS.items()}
def strict_ok(r, pid):
    x = ev[r].get(pid, {}); return x.get('status') == 'ok' and x.get('tests') == x.get('pass_on_correct')
def killed(r, pid, mut):
    if not strict_ok(r, pid): return 0
    m = ev[r][pid]['mutants'].get(mut); return int(m['detected']) if m and m['status'] == 'ok' else 0
out = {'rates': {}, 'strict_problems': {}, 'contrasts': {}}
for r in RUNS:
    k = sum(killed(r, p, m) for p, m in units); out['rates'][' '.join(r)] = dict(killed=k, n=len(units), rate=k/len(units), ci=wilson(k, len(units)))
    out['strict_problems'][' '.join(r)] = sum(strict_ok(r, p) for p in {p for p, _ in units})
C = {'RQ1 general': (('general','generic'),('general','loop')), 'RQ1 coder': (('coder','generic'),('coder','loop')),
     'RQ2 generic prompt': (('general','generic'),('coder','generic')), 'RQ2 loop prompt': (('general','loop'),('coder','loop'))}
ps = []
for n, (a, b) in C.items():
    oa = sum(1 for p, m in units if killed(a, p, m) and not killed(b, p, m)); ob = sum(1 for p, m in units if killed(b, p, m) and not killed(a, p, m))
    pv = binom_two_sided(min(oa, ob), oa + ob); ps.append(pv); out['contrasts'][n] = dict(only_a=oa, only_b=ob, p_exact=pv)
for (n, r), ph in zip(out['contrasts'].items(), holm(ps)): r['p_holm_over_4'] = ph

# problem-level check: the problem is the independent unit
from collections import defaultdict
by_p = defaultdict(list)
for p, m in units: by_p[p].append(m)
def prate(r, p): return sum(killed(r, p, m) for m in by_p[p]) / len(by_p[p])
out['problem_level'] = {}
ps2 = []
for n, (a, b) in C.items():
    d = [prate(b, p) - prate(a, p) for p in by_p]
    hi = sum(1 for x in d if x > 1e-12); lo = sum(1 for x in d if x < -1e-12)
    pv = binom_two_sided(min(hi, lo), hi + lo); ps2.append(pv)
    out['problem_level'][n] = dict(problems=len(d), b_higher=hi, a_higher=lo, ties=len(d) - hi - lo, p_exact=pv)
for (n, r), ph in zip(out['problem_level'].items(), holm(ps2)): r['p_holm_over_4'] = ph
tag = '_rep2' if '_rep2' in next(iter(RUNS.values())) else ''
(root / 'results' / f'analysis_strict_ci{tag}.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
