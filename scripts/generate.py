"""Generate JUnit tests for each problem (CORRECT code in the prompt = regression scenario).
usage: python scripts/generate.py <model_name> [--prompt generic|loop] [--problems 000 001 ...]
  generic -> results/generated/<model>/<pid>.md        (same folder name as before)
  loop    -> results/generated/<model>_loop/<pid>.md"""
import argparse, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from forloop import llm, prompt
ap = argparse.ArgumentParser(); ap.add_argument('model'); ap.add_argument('--problems', nargs='*')
ap.add_argument('--prompt', choices=sorted(prompt.VARIANTS), default='generic')
ap.add_argument('--tag', default='', help='optional suffix for a replicate run, e.g. _rep2; output folder name gets this suffix')
a = ap.parse_args()
name = a.model.replace('/', '_').replace(':', '_') + ('' if a.prompt == 'generic' else '_' + a.prompt) + a.tag
out = root / 'results' / 'generated' / name; out.mkdir(parents=True, exist_ok=True)
pids = a.problems or sorted({p.parent.name for p in (root / 'mutants').glob('*/*/meta.json')})
for pid in pids:
    f = out / f'{pid}.md'
    if f.exists(): continue
    code = (root / 'problems' / pid / 'Solution.java').read_text(encoding='utf-8')
    f.write_text(llm.chat(a.model, prompt.build(code, a.prompt)), encoding='utf-8'); print('generated', name, pid, flush=True)
