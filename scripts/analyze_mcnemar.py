"""Paired analysis of the 2x2 design (stdlib only; no scipy needed).
usage: python scripts/analyze_mcnemar.py            -> results/analysis_mcnemar.json + printed table (all 306 valid mutants)
       python scripts/analyze_mcnemar.py --main     -> main analysis of the report: drops problem 075 and the COND_OP mutants (242 mutants), writes analysis_mcnemar_main.json
       add --tag _rep2 to read the second run (eval_*_rep2.json); the output file name gets the same suffix
Unit of analysis = one valid mutant (problem, mutant). Outcome = killed (>=1 effective test) or not.
Rules (design defaults, stated in the report):
  * problem with no usable test class / compile error on the correct code -> its mutants count as NOT killed (reason logged in eval json);
  * a mutant run that hit timeout/run error in either compared run -> that unit is excluded from that pair and counted in 'excluded'.
Tests: exact McNemar (two-sided binomial on discordant pairs); RQ3 = exact sign test on (coder gain - general gain);
Holm correction over the 4 primary contrasts, and separately over the 6 mutant types per contrast (exploratory);
Wilson 95% CI for each kill rate."""
import json, math, pathlib, itertools, sys
root = pathlib.Path(__file__).resolve().parent.parent
TAG = sys.argv[sys.argv.index('--tag') + 1] if '--tag' in sys.argv else ''
MAIN = '--main' in sys.argv
RUNS = {('general', 'generic'): 'qwen2.5_7b' + TAG, ('general', 'loop'): 'qwen2.5_7b_loop' + TAG,
        ('coder', 'generic'): 'qwen2.5-coder_7b' + TAG, ('coder', 'loop'): 'qwen2.5-coder_7b_loop' + TAG}

def binom_two_sided(k, n):
    """exact two-sided p for k successes in n trials at p=0.5"""
    if n == 0: return 1.0
    pm = [math.comb(n, i) for i in range(n + 1)]
    thr = pm[k]
    return min(1.0, sum(c for c in pm if c <= thr) / 2 ** n)

def wilson(k, n, z=1.96):
    if n == 0: return (float('nan'),) * 2
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)

def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0] * len(ps); run = 0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i])); adj[i] = run
    return adj

def load(name, units):
    f = root / 'results' / f'eval_{name}.json'
    if not f.exists(): return None
    ev = json.loads(f.read_text()); out = {}
    for pid, mut, cat in units:
        rec = ev.get(pid)
        if rec is None or rec.get('status') != 'ok': out[(pid, mut)] = 0; continue   # no valid test -> not killed
        m = rec['mutants'].get(mut)
        if m is None or m['status'] != 'ok': out[(pid, mut)] = None; continue        # timeout/run error -> excluded
        out[(pid, mut)] = int(m['detected'])
    return out

def mcnemar(a, b, units, only=None):
    b01 = b10 = both = none = excl = 0
    for pid, mut, cat in units:
        if only and cat != only: continue
        x, y = a[(pid, mut)], b[(pid, mut)]
        if x is None or y is None: excl += 1; continue
        if x and y: both += 1
        elif not x and not y: none += 1
        elif y: b01 += 1      # only b kills
        else: b10 += 1        # only a kills
    n = b01 + b10
    ka = both + b10; kb = both + b01; N = both + none + n
    return dict(n_units=N, excluded=excl, kill_a=ka, kill_b=kb, only_a=b10, only_b=b01, p_exact=binom_two_sided(min(b01, b10), n),
                rate_a=ka / N if N else None, rate_b=kb / N if N else None, ci_a=wilson(ka, N), ci_b=wilson(kb, N))

def main():
    filt = json.loads((root / 'results' / 'filter_results.json').read_text())
    units = []
    for k, v in sorted(filt.items()):
        if k.startswith('mutant:') and v == 'FAIL':
            pid, mut = k[7:].split('/'); cat = json.loads((root / 'mutants' / pid / mut / 'meta.json').read_text())['category']
            if MAIN and (pid == '075' or cat == 'COND_OP'): continue
            units.append((pid, mut, cat))
    data = {k: load(v, units) for k, v in RUNS.items()}
    missing = [RUNS[k] for k, v in data.items() if v is None]
    if missing: raise SystemExit(f'missing eval files: {missing}')
    cats = sorted({c for _, _, c in units})
    contrasts = {'RQ1 loop vs generic | general model': (('general', 'generic'), ('general', 'loop')),
                 'RQ1 loop vs generic | coder model': (('coder', 'generic'), ('coder', 'loop')),
                 'RQ2 coder vs general | generic prompt': (('general', 'generic'), ('coder', 'generic')),
                 'RQ2 coder vs general | loop prompt': (('general', 'loop'), ('coder', 'loop'))}
    res = {'n_valid_mutants': len(units), 'primary': {}, 'by_type': {}}
    ps = []
    for name, (a, b) in contrasts.items():
        r = mcnemar(data[a], data[b], units); res['primary'][name] = r; ps.append(r['p_exact'])
    for (name, r), ph in zip(res['primary'].items(), holm(ps)): r['p_holm_over_4'] = ph
    # by_type: kill rates per mutant type are descriptive (Table 9 of the report). The p values in this block are NOT used in the report,
    # because single mutant types have too few mutants for tests.
    res['by_type_note'] = 'descriptive only; the report does not test single mutant types'
    for name, (a, b) in contrasts.items():
        rows = {c: mcnemar(data[a], data[b], units, only=c) for c in cats}
        for (c, r), ph in zip(rows.items(), holm([r['p_exact'] for r in rows.values()])): r['p_holm_over_types'] = ph
        res['by_type'][name] = rows
    # RQ3 interaction: per unit, (coder gain from loop prompt) - (general gain from loop prompt); exact sign test on nonzero differences
    pos = neg = 0
    for pid, mut, _ in units:
        v = [data[k][(pid, mut)] for k in (('general', 'generic'), ('general', 'loop'), ('coder', 'generic'), ('coder', 'loop'))]
        if None in v: continue
        d = (v[3] - v[2]) - (v[1] - v[0])
        pos += d > 0; neg += d < 0
    res['RQ3_interaction'] = dict(coder_gains_more=pos, general_gains_more=neg, p_exact=binom_two_sided(min(pos, neg), pos + neg))
    (root / 'results' / ('analysis_mcnemar' + ('_main' if MAIN else '') + TAG + '.json')).write_text(json.dumps(res, indent=1, default=str))
    print(f"valid mutants: {len(units)}")
    for n, r in res['primary'].items():
        print(f"{n}: {r['rate_a']:.3f} -> {r['rate_b']:.3f}  only_a={r['only_a']} only_b={r['only_b']}  p={r['p_exact']:.4f}  Holm={r['p_holm_over_4']:.4f}  excluded={r['excluded']}")
    print('RQ3', res['RQ3_interaction'])
if __name__ == '__main__': main()
