"""Counts quoted in the report that are not produced by the other analysis scripts.
Reads results/eval_*.json, results/generated/<model>/*.md and results/filter_results.json; writes results/report_checks.json.
Main data set: the 55 problems of the 242-mutant analysis (problem 075 removed, COND_OP mutants dropped).
Usage: python scripts/report_checks.py"""
import json, pathlib, re, statistics, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'scripts'))
from evaluate import extract
R = root / 'results'
C = {'C1':'qwen2.5_7b','C2':'qwen2.5_7b_loop','C3':'qwen2.5-coder_7b','C4':'qwen2.5-coder_7b_loop'}
fr = json.load(open(R/'filter_results.json'))
ALL = sorted(tuple(k[7:].split('/')) for k, v in fr.items() if k.startswith('mutant:') and v == 'FAIL')
cat = {k: json.load(open(root/'mutants'/k[0]/k[1]/'meta.json'))['category'] for k in ALL}
KEYS = [k for k in ALL if k[0] != '075' and cat[k] != 'COND_OP']
PIDS = sorted({k[0] for k in KEYS})
out = {'n_mutants': len(KEYS), 'n_problems': len(PIDS)}
for rep, tag in ((0, ''), (1, '_rep2')):
    ev = {c: json.load(open(R/f'eval_{n}{tag}.json')) for c, n in C.items()}
    res = {}
    # tests among the suites that compile, suites that pass completely
    res['tests_in_compiling_suites'] = {c: sum(ev[c][p]['tests'] for p in PIDS if ev[c][p]['status'] == 'ok') for c in C}
    res['suites_passing_completely'] = {c: sum(1 for p in PIDS if ev[c][p]['status'] == 'ok' and ev[c][p]['pass_on_correct'] == ev[c][p]['tests'] and ev[c][p]['tests'] > 0) for c in C}
    # compiled suites in which no test passes on the correct code
    nopass = {c: [p for p in PIDS if ev[c][p]['status'] == 'ok' and ev[c][p]['pass_on_correct'] == 0] for c in C}
    res['compiled_no_test_passes'] = {c: len(v) for c, v in nopass.items()}
    # assertions per test method in those suites (rough count of 'assert' calls per @Test method)
    def per_method(c, p):
        md = (R/'generated'/(C[c] + tag)/f'{p}.md').read_text(encoding='utf-8')
        src = extract(md)
        parts = re.split(r'@Test', src)[1:]
        return [len(re.findall(r'\bassert\w*\s*\(', x)) for x in parts]
    med = {}
    for c in C:
        vals = [statistics.median(per_method(c, p)) for p in nopass[c] if per_method(c, p)]
        med[c] = statistics.median(vals) if vals else None
    res['median_assertions_per_test_method_in_compiled_suites_with_no_passing_test'] = med
    res['median_test_methods_per_suite_in_compiled_suites_with_no_passing_test'] = {c: (statistics.median([len(per_method(c, p)) for p in nopass[c]]) if nopass[c] else None) for c in C}
    # compile or run errors whose reply is cut off: a code fence is opened and never closed
    trunc = {}
    for c in C:
        lst = []
        for p in PIDS:
            if ev[c][p]['status'] != 'ok':
                md = (R/'generated'/(C[c] + tag)/f'{p}.md').read_text(encoding='utf-8').rstrip()
                if md.count('```') % 2 == 1: lst.append(p)   # code fence opened but never closed
        trunc[c] = lst
    res['error_suites_with_unclosed_code_fence_truncated_reply'] = trunc
    # mutants not killed by any of the four conditions, by category
    notk = {}
    for k in KEYS:
        if not any(ev[c][k[0]]['status'] == 'ok' and ev[c][k[0]]['mutants'][k[1]]['status'] == 'ok' and ev[c][k[0]]['mutants'][k[1]]['detected'] for c in C):
            notk[cat[k]] = notk.get(cat[k], 0) + 1
    res['mutants_killed_by_no_condition_by_category'] = notk
    out['run%d' % (rep + 1)] = res
# generated files identical in run 1 and run 2 (Section 3.5 of the report: 55 / 24 / 53 / 50 of 55)
out['identical_generated_files_run1_vs_run2'] = {c: sum((R/'generated'/n/f'{p}.md').read_bytes() == (R/'generated'/(n + '_rep2')/f'{p}.md').read_bytes() for p in PIDS) for c, n in C.items()}
json.dump(out, open(R/'report_checks.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
