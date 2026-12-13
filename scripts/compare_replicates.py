"""Compare run 1 with replicate 2 (eval_*_rep2.json): per-run kill rates, units that flip, and the four primary contrasts repeated on rep2.
Does not overwrite analysis_mcnemar.json. Writes results/analysis_replicates.json.
With --main it uses the main data set of the report (drops problem 075 and the COND_OP mutants, 242 mutants) and writes results/analysis_replicates_main.json."""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'scripts'))
import analyze_mcnemar as A
filt = json.loads((root / 'results' / 'filter_results.json').read_text())
MAIN = '--main' in sys.argv
units = []
for k, v in sorted(filt.items()):
    if k.startswith('mutant:') and v == 'FAIL':
        pid, mut = k[7:].split('/'); cat = json.loads((root / 'mutants' / pid / mut / 'meta.json').read_text())['category']
        if MAIN and (pid == '075' or cat == 'COND_OP'): continue
        units.append((pid, mut, cat))
R1 = A.RUNS; R2 = {k: v + '_rep2' for k, v in A.RUNS.items()}
d1 = {k: A.load(v, units) for k, v in R1.items()}; d2 = {k: A.load(v, units) for k, v in R2.items()}
out = {'per_run': {}, 'rep2_primary': {}}
def rate(d): v = [x for x in d.values() if x is not None]; return sum(v), len(v)
for k in R1:
    a, b = d1[k], d2[k]; ka, na = rate(a); kb, nb = rate(b)
    flips = sum(1 for u in a if a[u] is not None and b[u] is not None and a[u] != b[u])
    gained = sum(1 for u in a if a[u] == 0 and b[u] == 1); lost = sum(1 for u in a if a[u] == 1 and b[u] == 0)
    out['per_run']['/'.join(k)] = dict(run1=f'{ka}/{na}', rep2=f'{kb}/{nb}', rate1=ka/na, rate2=kb/nb, flipped_units=flips, gained_in_rep2=gained, lost_in_rep2=lost)
C = {'RQ1 general': (('general','generic'),('general','loop')), 'RQ1 coder': (('coder','generic'),('coder','loop')),
     'RQ2 generic prompt': (('general','generic'),('coder','generic')), 'RQ2 loop prompt': (('general','loop'),('coder','loop'))}
ps = []
for n, (a, b) in C.items():
    r = A.mcnemar(d2[a], d2[b], units); out['rep2_primary'][n] = r; ps.append(r['p_exact'])
for (n, r), ph in zip(out['rep2_primary'].items(), A.holm(ps)): r['p_holm_over_4'] = ph
(root / 'results' / ('analysis_replicates_main.json' if MAIN else 'analysis_replicates.json')).write_text(json.dumps(out, indent=1, default=str))
print('per run (valid-mutant units; invalid problems count as not killed)')
for n, r in out['per_run'].items(): print(f"  {n}: run1 {r['run1']} ({r['rate1']:.3f})  rep2 {r['rep2']} ({r['rate2']:.3f})  flipped={r['flipped_units']} (+{r['gained_in_rep2']}/-{r['lost_in_rep2']})")
print('primary contrasts on rep2')
for n, r in out['rep2_primary'].items(): print(f"  {n}: {r['rate_a']:.3f}->{r['rate_b']:.3f} only_a={r['only_a']} only_b={r['only_b']} Holm={r['p_holm_over_4']:.4f}")
