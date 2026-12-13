"""Determinism check: ask each model twice for the same prompt on 5 problems and compare the raw outputs.
usage: python scripts/determinism_check.py        -> results/determinism.json (does not touch results/generated)"""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from forloop import llm, prompt
MODELS = ['qwen2.5:7b', 'qwen2.5-coder:7b']; PIDS = ['000', '005', '009', '014', '015']; VARIANTS = ['generic', 'loop']
res = {}
for m in MODELS:
    for v in VARIANTS:
        for pid in PIDS:
            code = (root / 'problems' / pid / 'Solution.java').read_text(encoding='utf-8')
            a = llm.chat(m, prompt.build(code, v)); b = llm.chat(m, prompt.build(code, v))
            res[f'{m}|{v}|{pid}'] = dict(identical=(a == b), len_a=len(a), len_b=len(b)); print(m, v, pid, a == b, flush=True)
n = len(res); k = sum(r['identical'] for r in res.values())
res['_summary'] = dict(pairs=n, identical=k)
(root / 'results' / 'determinism.json').write_text(json.dumps(res, indent=1)); print(f'{k}/{n} pairs identical')
