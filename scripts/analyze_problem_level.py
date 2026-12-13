"""Problem-level analysis of the main data set (55 problems, 242 mutants; drops problem 075 and COND_OP). stdlib only.
usage: python scripts/analyze_problem_level.py [--tag _rep2]   -> results/analysis_problem_level[_rep2].json
Unit = problem; value = kill rate of its mutants. Paired exact sign test (ties dropped), Holm over the 4 contrasts.
A) compiles and runs on the correct code in both conditions (weaker rule) ; A2) usable in both: compiles and at least one test passes on the correct code (the rule of the report) ; B) all problems, an unusable suite counts as kill rate 0.
RQ3 = sign test on (coder gain from loop prompt) - (general gain from loop prompt)."""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'scripts'))
from analyze_mcnemar import RUNS, binom_two_sided, holm
filt = json.loads((root / 'results' / 'filter_results.json').read_text())
units = {}
for k, v in sorted(filt.items()):
    if k.startswith('mutant:') and v == 'FAIL':
        pid, mut = k[7:].split('/'); cat = json.loads((root / 'mutants' / pid / mut / 'meta.json').read_text())['category']
        if pid == '075' or cat == 'COND_OP': continue
        units.setdefault(pid, []).append(mut)
ev = {k: json.loads((root / 'results' / f'eval_{n}.json').read_text()) for k, n in RUNS.items()}
def compiles(r, pid): return ev[r].get(pid, {}).get('status') == 'ok'
def usable(r, pid): x = ev[r].get(pid, {}); return x.get('status') == 'ok' and x.get('pass_on_correct', 0) > 0
def rate(r, pid):
    if not usable(r, pid): return 0.0
    ms = ev[r][pid]['mutants']; v = [ms.get(m) for m in units[pid]]
    v = [int(x['detected']) for x in v if x is not None and x['status'] == 'ok']
    return sum(v) / len(v) if v else None
C = {'RQ1 general': (('general','generic'),('general','loop')), 'RQ1 coder': (('coder','generic'),('coder','loop')),
     'RQ2 generic prompt': (('general','generic'),('coder','generic')), 'RQ2 loop prompt': (('general','loop'),('coder','loop'))}
def sign(d):
    hi = sum(1 for x in d if x > 1e-12); lo = sum(1 for x in d if x < -1e-12)
    return hi, lo, binom_two_sided(min(hi, lo), hi + lo)
out = {'n_problems': len(units), 'n_mutants': sum(len(v) for v in units.values())}
for label, need, fn in (('A_compiles_in_both', True, compiles), ('A2_usable_in_both', True, usable), ('B_unusable_as_zero', False, usable)):
    res = {}; ps = []
    for n, (a, b) in C.items():
        d = []
        for pid in units:
            if need and not (fn(a, pid) and fn(b, pid)): continue
            x, y = rate(a, pid), rate(b, pid)
            if x is None or y is None: continue
            d.append(y - x)
        hi, lo, p = sign(d); res[n] = dict(problems=len(d), b_higher=hi, a_higher=lo, ties=len(d) - hi - lo, p_exact=p); ps.append(p)
    for (n, r), ph in zip(res.items(), holm(ps)): r['p_holm_over_4'] = ph
    d = []
    for pid in units:
        if need and not all(fn(r, pid) for r in RUNS): continue
        vals = [rate(r, pid) for r in (('general','generic'),('general','loop'),('coder','generic'),('coder','loop'))]
        if None in vals: continue
        d.append((vals[3] - vals[2]) - (vals[1] - vals[0]))
    hi, lo, p = sign(d); res['RQ3 interaction'] = dict(problems=len(d), coder_more=hi, general_more=lo, ties=len(d) - hi - lo, p_exact=p)
    out[label] = res
tag = '_rep2' if '_rep2' in next(iter(RUNS.values())) else ''
(root / 'results' / f'analysis_problem_level{tag}.json').write_text(json.dumps(out, indent=1))
for lab in ('A_compiles_in_both', 'A2_usable_in_both', 'B_unusable_as_zero'):
    print(lab)
    for n, r in out[lab].items(): print(' ', n, r)

# mutant-level comparison restricted to problems that are usable (A2) or compile (A) in both compared conditions
mres = {}
for label, fn in (('A_compiles_in_both', compiles), ('A2_usable_in_both', usable)):
    res = {}; ps = []
    for n, (a, b) in C.items():
        oa = ob = both = none = 0; probs = set()
        for pid in units:
            if not (fn(a, pid) and fn(b, pid)): continue
            for m in units[pid]:
                xa, xb = ev[a][pid]['mutants'].get(m), ev[b][pid]['mutants'].get(m)
                if xa is None or xb is None or xa['status'] != 'ok' or xb['status'] != 'ok': continue
                x, y = int(xa['detected']), int(xb['detected']); probs.add(pid)
                if x and y: both += 1
                elif not x and not y: none += 1
                elif y: ob += 1
                else: oa += 1
        p = binom_two_sided(min(oa, ob), oa + ob); ps.append(p)
        res[n] = dict(problems=len(probs), mutants=both + none + oa + ob, only_a=oa, only_b=ob, p_exact=p)
    for (n, r), ph in zip(res.items(), holm(ps)): r['p_holm_over_4'] = ph
    mres[label] = res
out['mutant_level_restricted'] = mres
(root / 'results' / f'analysis_problem_level{tag}.json').write_text(json.dumps(out, indent=1))
print('mutant-level, restricted problems')
for lab, res in mres.items():
    print(lab)
    for n, r in res.items(): print(' ', n, r)
