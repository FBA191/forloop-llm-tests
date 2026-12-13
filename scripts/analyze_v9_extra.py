"""Extra tables for the report: failure decomposition, per-contrast table for both runs, sensitivity S4 (without COND_OP).
Reads results/eval_*.json only. Writes results/analysis_v9_extra.json."""
import json, math, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
R = root / 'results'
C = {'gen':'qwen2.5_7b','genL':'qwen2.5_7b_loop','cod':'qwen2.5-coder_7b','codL':'qwen2.5-coder_7b_loop'}
def load(c, rep): return json.load(open(R / f'eval_{C[c]}{"_rep2" if rep else ""}.json'))
def comb(n,k): return math.comb(n,k)
def pexact(b,c):
    n=b+c
    if n==0: return 1.0
    k=min(b,c); return min(1.0, 2*sum(comb(n,i) for i in range(k+1))/2**n)
def wilson(k,n,z=1.96):
    p=k/n; d=1+z*z/n; ce=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return [ce-h,ce+h]
def units(ev):
    out={}
    for pid,r in ev.items():
        if r.get('status')!='ok': 
            continue
        for m,v in r['mutants'].items(): out[(pid,m)]=int(v['detected']) if v['status']=='ok' else None
    return out
def allunits(evs):
    keys=set()
    for ev in evs.values():
        for pid,r in ev.items():
            if r.get('status')=='ok': keys|={(pid,m) for m in r['mutants']}
    return keys
def cat(pid,m):
    return json.loads((root/'mutants'/pid/m/'meta.json').read_text())['category']
res={}
for rep in (0,1):
    evs={c:load(c,rep) for c in C}
    U={c:units(evs[c]) for c in C}
    fr=json.load(open(R/'filter_results.json'))
    keys=sorted(tuple(k[len('mutant:'):].split('/')) for k,v in fr.items() if k.startswith('mutant:') and v=='FAIL')
    # decomposition
    dec={}
    for c in C:
        u=ok=err=nopass=0
        for pid,r in evs[c].items():
            st=r.get('status')
            if st=='ok':
                if r['pass_on_correct']>0: ok+=1
                else: nopass+=1
            else: err+=1
        dec[c]=dict(usable=ok,compile_or_run_error=err,compiled_no_test_passes=nopass)
    def table(keyset):
        t={}
        pairs=[('RQ1 general: loop vs generic','gen','genL'),('RQ1 coder: loop vs generic','cod','codL'),
               ('RQ2 generic prompt: coder vs general','gen','cod'),('RQ2 loop prompt: coder vs general','genL','codL')]
        ps=[]
        for name,a,b in pairs:
            ka=[U[a].get(k,0) or 0 for k in keyset]; kb=[U[b].get(k,0) or 0 for k in keyset]
            n=len(keyset); oa=sum(1 for x,y in zip(ka,kb) if x and not y); ob=sum(1 for x,y in zip(ka,kb) if y and not x)
            p=pexact(oa,ob); ps.append(p)
            t[name]=dict(n=n,kill_a=sum(ka),kill_b=sum(kb),rate_a=sum(ka)/n,rate_b=sum(kb)/n,ci_a=wilson(sum(ka),n),ci_b=wilson(sum(kb),n),only_a=oa,only_b=ob,p=p,diff=(sum(kb)-sum(ka))/n)
        order=sorted(range(4),key=lambda i:ps[i]); adj=[0]*4; run=0
        for r,i in enumerate(order):
            run=max(run,min(1,(4-r)*ps[i])); adj[i]=run
        for i,(name,_,_) in enumerate(pairs): t[name]['p_holm']=adj[i]
        return t
    full=table(keys)
    nocond=table([k for k in keys if cat(*k)!='COND_OP'])
    # RQ3 at mutant level is not used; per-problem sign test for interaction
    pids=sorted({k[0] for k in keys})
    def prate(c,pid):
        ks=[k for k in keys if k[0]==pid]; return sum(U[c].get(k,0) or 0 for k in ks)/len(ks)
    gains=[(prate('codL',p)-prate('cod',p))-(prate('genL',p)-prate('gen',p)) for p in pids]
    pos=sum(g>0 for g in gains); neg=sum(g<0 for g in gains)
    # problem-level sign tests for 4 contrasts
    sign={}
    for name,a,b in [('gen: loop vs generic','gen','genL'),('cod: loop vs generic','cod','codL'),('generic: coder vs general','gen','cod'),('loop: coder vs general','genL','codL')]:
        d=[prate(b,p)-prate(a,p) for p in pids]; sign[name]=dict(up=sum(x>0 for x in d),down=sum(x<0 for x in d),p=pexact(sum(x>0 for x in d),sum(x<0 for x in d)))
    res[f'run{rep+1}']=dict(decomposition=dec,mutant_level=full,without_COND_OP=nocond,rq3_problem_level=dict(pos=pos,neg=neg,ties=len(pids)-pos-neg,p=pexact(pos,neg)),sign_tests=sign,n_problems=len(pids))
json.dump(res,open(R/'analysis_v9_extra.json','w'),indent=1)
for r,v in res.items():
    print(r,'decomp',v['decomposition']); print(' RQ3',v['rq3_problem_level']); print(' sign',{k:(x['up'],x['down'],round(x['p'],3)) for k,x in v['sign_tests'].items()})
    for k,x in v['mutant_level'].items(): print(' ML',k,x['n'],round(x['rate_a'],3),round(x['rate_b'],3),x['only_a'],x['only_b'],'p=%.2g holm=%.2g'%(x['p'],x['p_holm']))
    for k,x in v['without_COND_OP'].items(): print(' noCOND',k,x['n'],round(x['rate_a'],3),round(x['rate_b'],3),'holm=%.2g'%x['p_holm'])
