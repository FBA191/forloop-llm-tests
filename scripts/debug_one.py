"""Diagnostic: run ONE generated test file on the correct solution and print what happens. Changes nothing.
usage: python scripts\debug_one.py [run_name] [problem_id]   (defaults: qwen2.5_7b 000)"""
import os, pathlib, re, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
os.environ['JUNIT_JAR'] = str(root / 'lib' / 'junit-4.13.2.jar')
os.environ['HAMCREST_JAR'] = str(root / 'lib' / 'hamcrest-core-1.3.jar')
sys.path.insert(0, str(root / 'scripts'))
import evaluate as ev
name = sys.argv[1] if len(sys.argv) > 1 else 'qwen2.5_7b'
pid = sys.argv[2] if len(sys.argv) > 2 else '000'
for cmd in (['java', '-version'], ['javac', '-version']):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(' '.join(cmd), '->', (r.stderr or r.stdout).strip().splitlines()[:2])
md = (root / 'results' / 'generated' / name / f'{pid}.md').read_text(encoding='utf-8')
src = ev.extract(md)
cls = re.search(r'public\s+class\s+(\w+)', src).group(1)
sol = (root / 'problems' / pid / 'Solution.java').read_text(encoding='utf-8')
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t) / 'x'
    res = ev.run_class(src, cls, sol, t)
    print('tests found:', None if res is None else len(res))
    print('error:', ev.LAST_ERROR.get('msg'))
    cp = os.pathsep.join([ev.JUNIT, ev.HAM, '.'])
    r = subprocess.run(['java', '-cp', cp, 'RunTests', cls], cwd=t, capture_output=True, text=True)
    print('--- java stdout:', r.stdout[:400]); print('--- java stderr:', r.stderr[:800])
