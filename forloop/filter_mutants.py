"""Keep only mutants that (a) compile and (b) are KILLED by the benchmark's own reference test.
Also verifies that the correct solutions pass the reference test.
(b) guarantees non-equivalence; surviving mutants are dropped (they may be equivalent)."""
import json, pathlib, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
root = pathlib.Path(__file__).resolve().parent.parent

def run(src_dir, tag):
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        shutil.copy(src_dir / 'Solution.java', t)
        shutil.copy(root / 'problems' / tag.split('/')[0] / 'Main.java', t)
        c = subprocess.run(['javac', '-proc:none', 'Solution.java', 'Main.java'], cwd=t, capture_output=True, text=True)
        if c.returncode:
            return 'COMPILE_ERROR'
        try:
            r = subprocess.run(['java', '-Xss512k', 'Main'], cwd=t, capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:
            return 'TIMEOUT'
        return 'PASS' if r.returncode == 0 else 'FAIL'

def job(item):
    kind, d, tag = item
    return kind, tag, run(d, tag)

if __name__ == '__main__':
    sys.path.insert(0, str(root / 'scripts'))
    from evaluate import check_java   # stops unless java and javac are both version 11 (problem 075 passed this filter under another javac)
    check_java()
    items = [('correct', p, p.name) for p in sorted((root / 'problems').iterdir())]
    items += [('mutant', m, f'{m.parent.name}/{m.name}') for m in sorted((root / 'mutants').glob('*/*'))]
    res = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for n, (kind, tag, out) in enumerate(ex.map(job, items)):
            res[f'{kind}:{tag}'] = out
            if n % 50 == 0: print(n, len(items), flush=True)
    (root / 'results' / 'filter_results.json').write_text(json.dumps(res, indent=1))
    from collections import Counter
    print('correct :', Counter(v for k, v in res.items() if k.startswith('correct')))
    print('mutants :', Counter(v for k, v in res.items() if k.startswith('mutant')))
