"""Run generated tests on the CORRECT solution and on every VALID for-loop mutant of the problem.
Classification per test (Zhao et al.): effective = pass on correct & fail on mutant;
misguided = fail on correct & pass on mutant; TN = pass/pass; FP = fail/fail.
A mutant is DETECTED if at least one effective test exists.
usage: python scripts/evaluate.py <generated_dir_name>  -> results/eval_<name>.json"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile
root = pathlib.Path(__file__).resolve().parent.parent
JUNIT = os.environ.get('JUNIT_JAR', '/opt/gradle-8.14.3/lib/junit-4.13.2.jar')
HAM = os.environ.get('HAMCREST_JAR', '/opt/gradle-8.14.3/lib/hamcrest-core-1.3.jar')
CP_SEP = os.pathsep

def extract(md):
    m = re.findall(r'```(?:java)?\s*\n(.*?)```', md, re.S)
    return max(m, key=len) if m else md

STD_IMPORTS = ("import java.util.*;\nimport java.util.function.*;\nimport java.util.stream.*;\nimport java.math.*;\n"
               "import java.lang.*;\nimport org.junit.*;\nimport static org.junit.Assert.*;\n")

def with_imports(src):
    """Prepend common JDK/JUnit imports, as Zhao et al. do, so missing imports do not count as failures.
    Duplicate imports are legal Java; a `package` line, if any, is removed (tests live in the default package)."""
    src = re.sub(r'^\s*package\s+[\w.]+\s*;', '', src, flags=re.M)
    return STD_IMPORTS + src

LAST_ERROR = {}

def run_class(tests_src, cls, sol_src, work):
    tests_src = with_imports(tests_src)
    work.mkdir(parents=True, exist_ok=True)
    (work / 'Solution.java').write_text(sol_src, encoding='utf-8')
    (work / f'{cls}.java').write_text(tests_src, encoding='utf-8')
    cp = CP_SEP.join([JUNIT, HAM, '.'])
    c = subprocess.run(['javac', '-proc:none', '-cp', cp, 'Solution.java', f'{cls}.java'], cwd=work, capture_output=True, text=True)
    if c.returncode:
        LAST_ERROR['msg'] = c.stderr.strip()[:600]
        return None
    shutil.copy(root / 'java' / 'RunTests.java', work)
    rc = subprocess.run(['javac', '-proc:none', '-cp', cp, 'RunTests.java'], cwd=work, capture_output=True, text=True)
    if rc.returncode:
        LAST_ERROR['msg'] = 'RunTests compile failed: ' + rc.stderr.strip()[:500]
        return None
    try:
        r = subprocess.run(['java', '-cp', cp, 'RunTests', cls], cwd=work, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return None
    res = {l.split(' ', 1)[1]: l.startswith('PASS') for l in r.stdout.splitlines() if l[:5] in ('PASS ', 'FAIL ')}
    if not res:
        LAST_ERROR['msg'] = 'no tests ran. stderr: ' + (r.stderr.strip() or r.stdout.strip() or 'empty')[:500]
        return None
    return res

def _major(cmd):
    r = subprocess.run([cmd, '-version'], capture_output=True, text=True)
    m = re.search(r'(?:version "|javac )(\d+)(?:\.(\d+))?', r.stdout + r.stderr)
    if not m: return None
    return int(m.group(2)) if m.group(1) == '1' else int(m.group(1))

def check_java():
    """java and javac must be the same major version (a mismatch makes every test fail to start)."""
    j, c = _major('java'), _major('javac')
    if j != c or c != 11:
        sys.exit(f'STOP: java is version {j} but javac is version {c}. Both must be 11. '
                 'Put the JDK 11 bin folder first in PATH, then run again.')

def main(name):
    check_java()
    gen = root / 'results' / 'generated' / name
    filt = json.loads((root / 'results' / 'filter_results.json').read_text())
    out = {}
    for md in sorted(gen.glob('*.md')):
        pid = md.stem
        src = extract(md.read_text(encoding='utf-8'))
        m = re.search(r'public\s+class\s+(\w+)', src)
        if not m: out[pid] = {'status': 'no_test_class'}; continue
        cls = m.group(1)
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            base = run_class(src, cls, (root / 'problems' / pid / 'Solution.java').read_text(encoding='utf-8'), t / 'correct')
            if base is None: out[pid] = {'status': 'compile_or_run_error_on_correct', 'error': LAST_ERROR.get('msg', 'run error / timeout')}; continue
            rec = {'status': 'ok', 'tests': len(base), 'pass_on_correct': sum(base.values()), 'mutants': {}}
            for mdir in sorted((root / 'mutants' / pid).glob('*')):
                if filt.get(f'mutant:{pid}/{mdir.name}') != 'FAIL': continue   # only valid (killed-by-reference) mutants
                res = run_class(src, cls, (mdir / 'Solution.java').read_text(encoding='utf-8'), t / mdir.name)
                cat = json.loads((mdir / 'meta.json').read_text())['category']
                if res is None: rec['mutants'][mdir.name] = {'category': cat, 'status': 'run_error'}; continue
                eff = [k for k in base if base[k] and not res.get(k, True)]
                mis = [k for k in base if not base[k] and res.get(k, False)]
                rec['mutants'][mdir.name] = {'category': cat, 'status': 'ok', 'effective': len(eff), 'misguided': len(mis),
                                             'detected': bool(eff)}
            out[pid] = rec
    (root / 'results' / f'eval_{name}.json').write_text(json.dumps(out, indent=1))
    det = [v for r in out.values() if r.get('status') == 'ok' for v in r['mutants'].values() if v['status'] == 'ok']
    print('mutants evaluated:', len(det), 'detected:', sum(v['detected'] for v in det))
if __name__ == '__main__': main(sys.argv[1])
