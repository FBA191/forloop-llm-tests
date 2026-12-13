"""Determinism check 2: regenerate the GENERIC prompt for a few problems, twice, and compare with the saved run1 and rep2 files.
usage: python scripts/determinism_check2.py   -> results/determinism2.json (does not touch results/generated)"""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from forloop import llm, prompt
MODELS = {'qwen2.5:7b': 'qwen2.5_7b', 'qwen2.5-coder:7b': 'qwen2.5-coder_7b'}
PIDS = ['000', '009', '014', '015', '005']
res = {}
for m, folder in MODELS.items():
    for pid in PIDS:
        code = (root / 'problems' / pid / 'Solution.java').read_text(encoding='utf-8')
        a = llm.chat(m, prompt.build(code, 'generic')); b = llm.chat(m, prompt.build(code, 'generic'))
        g = root / 'results' / 'generated'
        r1 = (g / folder / f'{pid}.md').read_text(encoding='utf-8')
        r2 = (g / (folder + '_rep2') / f'{pid}.md').read_text(encoding='utf-8')
        res[f'{m}|{pid}'] = dict(new_a_eq_new_b=(a == b), new_a_eq_run1=(a == r1), new_a_eq_rep2=(a == r2), run1_eq_rep2=(r1 == r2))
        print(m, pid, res[f'{m}|{pid}'], flush=True)
(root / 'results' / 'determinism2.json').write_text(json.dumps(res, indent=1))
print('DONE: new_a_eq_new_b', sum(v['new_a_eq_new_b'] for v in res.values()), '/', len(res),
      '| eq_run1', sum(v['new_a_eq_run1'] for v in res.values()), '| eq_rep2', sum(v['new_a_eq_rep2'] for v in res.values()))
