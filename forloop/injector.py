"""Inject for-loop faults into the CORRECT HumanEval-X Java solutions.

Categories (one fault per mutant, classic `for (init; cond; update)` headers only):
  BOUND_SHRINK  upper/lower limit moved one step inward   (i < n      -> i < n - 1)
  BOUND_EXTEND  limit moved one step outward              (i < n      -> i < n + 1)
  COND_OP       boundary operator flipped                 (< <-> <=,  > <-> >=)
  START         start index shifted                       (i = 0      -> i = 1)
  STEP          step changed                              (i++        -> i += 2)
  ACC_INIT      accumulator initialised wrongly just before the loop (sum = 0 -> sum = 1)
"""
import json, pathlib, re

HDR = re.compile(r'^(?P<ind>\s*)for\s*\(\s*(?P<init>[^;:()]*?)\s*;\s*(?P<cond>[^;]*?)\s*;\s*(?P<upd>[^;)]*?)\s*\)(?P<rest>.*)$')
INIT = re.compile(r'^(?P<typ>(?:final\s+)?\w[\w<>\[\]]*\s+)?(?P<var>\w+)\s*=\s*(?P<val>.+)$')
COND = re.compile(r'^(?P<lhs>.+?)\s*(?P<op><=|>=|<|>)\s*(?P<rhs>.+)$')
ACC = re.compile(r'^(?P<ind>\s*)(?P<typ>int|long|double|float|short)\s+(?P<name>\w+)\s*=\s*(?P<val>-?\d+(?:\.\d+)?)\s*;\s*$')

def _num(s):
    s = s.strip()
    return int(s) if re.fullmatch(r'-?\d+', s) else None

def _bump(expr, d):
    n = _num(expr)
    if n is not None:
        return str(n + d)
    m = re.fullmatch(r'(.+?)\s*([+-])\s*(\d+)', expr.strip())
    if m:
        base, sign, k = m.group(1), m.group(2), int(m.group(3))
        k = k if sign == '+' else -k
        k += d
        return base if k == 0 else f'{base} {"+" if k > 0 else "-"} {abs(k)}'
    return f'{expr.strip()} {"+" if d > 0 else "-"} {abs(d)}'

def mutate_header(m):
    """Yield (category, new_header_line_text_fragments) for one for-header match."""
    init, cond, upd = m['init'], m['cond'], m['upd']
    mi, mc = INIT.match(init), COND.match(cond)
    out = []
    if mc:
        lhs, op, rhs = mc['lhs'], mc['op'], mc['rhs']
        up = op in ('<', '<=')
        out.append(('BOUND_SHRINK', init, f'{lhs} {op} {_bump(rhs, -1 if up else 1)}', upd))
        out.append(('BOUND_EXTEND', init, f'{lhs} {op} {_bump(rhs, 1 if up else -1)}', upd))
        flip = {'<': '<=', '<=': '<', '>': '>=', '>=': '>'}[op]
        out.append(('COND_OP', init, f'{lhs} {flip} {rhs}', upd))
    if mi:
        d = 1 if upd.strip().endswith('++') or '+=' in upd else -1
        typ = mi['typ'] or ''
        out.append(('START', f'{typ}{mi["var"]} = {_bump(mi["val"], d)}', cond, upd))
    u = upd.strip()
    if re.fullmatch(r'\w+\+\+|\+\+\w+', u):
        v = re.sub(r'\+', '', u); out.append(('STEP', init, cond, f'{v} += 2'))
    elif re.fullmatch(r'\w+--|--\w+', u):
        v = re.sub(r'-', '', u); out.append(('STEP', init, cond, f'{v} -= 2'))
    else:
        ms = re.fullmatch(r'(\w+)\s*([+-])=\s*(\d+)', u)
        if ms:
            out.append(('STEP', init, cond, f'{ms[1]} {ms[2]}= {int(ms[3]) + 1}'))
    return out

def inject(src):
    lines = src.split('\n')
    muts = []
    for i, line in enumerate(lines):
        m = HDR.match(line)
        if not m:
            continue
        for cat, init, cond, upd in mutate_header(m):
            new = f'{m["ind"]}for ({init}; {cond}; {upd}){m["rest"]}'
            if new == line:
                continue
            muts.append((cat, i, line, new))
        if i > 0:
            a = ACC.match(lines[i - 1])
            if a:
                v = a['val']
                nv = '1' if v in ('0', '0.0') else '0' if v in ('1', '1.0') else None
                if nv is not None:
                    if '.' in v: nv += '.0'
                    new = f'{a["ind"]}{a["typ"]} {a["name"]} = {nv};'
                    muts.append(('ACC_INIT', i - 1, lines[i - 1], new))
    res = []
    for cat, i, old, new in muts:
        nl = list(lines); nl[i] = new
        res.append({'category': cat, 'line': i + 1, 'original': old.strip(), 'mutated': new.strip(), 'source': '\n'.join(nl)})
    return res

if __name__ == '__main__':
    root = pathlib.Path(__file__).resolve().parent.parent
    total = 0
    for pdir in sorted((root / 'problems').iterdir()):
        src = (pdir / 'Solution.java').read_text(encoding='utf-8')
        for k, mu in enumerate(inject(src)):
            mid = f'{k:02d}_{mu["category"]}'
            out = root / 'mutants' / pdir.name / mid
            out.mkdir(parents=True, exist_ok=True)
            (out / 'Solution.java').write_text(mu.pop('source'), encoding='utf-8')
            (out / 'meta.json').write_text(json.dumps(mu, ensure_ascii=False, indent=1), encoding='utf-8')
            total += 1
    print('candidate mutants:', total)
