"""Check with all 298 valid mutants and failure decomposition: all numbers of the report recomputed with problem 075 excluded (its REFERENCE Solution.java does not compile under Java 11),
and S1/S2 defined on USABLE suites (compiled AND at least one test passes on the correct code). Reads results/eval_*.json and filter_results.json.
Writes results/analysis_298_check.json (or argv[2]). Optional argv[1]: comma list of mutation categories to drop from the main sample, e.g. COND_OP (duplicates of bound mutants). Variant 'incl075' keeps 075 for comparison."""
import json, math, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'scripts'))
from analyze_mcnemar import binom_two_sided as bs, wilson, holm
R = root / 'results'
DROP=set(sys.argv[1].split(',')) if len(sys.argv)>1 and sys.argv[1] else set()
OUT=sys.argv[2] if len(sys.argv)>2 else 'analysis_298_check.json'
C = {'gen':'qwen2.5_7b','genL':'qwen2.5_7b_loop','cod':'qwen2.5-coder_7b','codL':'qwen2.5-coder_7b_loop'}
PAIRS=[('RQ1 general: loop vs generic','gen','genL'),('RQ1 coder: loop vs generic','cod','codL'),
       ('RQ2 generic prompt: coder vs general','gen','cod'),('RQ2 loop prompt: coder vs general','genL','codL')]
fr=json.load(open(R/'filter_results.json'))
ALL=sorted(tuple(k[7:].split('/')) for k,v in fr.items() if k.startswith('mutant:') and v=='FAIL')
cat={k:json.load(open(root/'mutants'/k[0]/k[1]/'meta.json'))['category'] for k in ALL}
def run(rep, excl):
    ev={c:json.load(open(R/f'eval_{C[c]}{"_rep2" if rep else ""}.json')) for c in C}
    keys=[k for k in ALL if k[0] not in excl and cat[k] not in DROP]
    pids=sorted({k[0] for k in keys})
    def st(c,p): r=ev[c][p]; return 'err' if r['status']!='ok' else ('usable' if r['pass_on_correct']>0 else 'nopass')
    def val(c,k):
        r=ev[c][k[0]]
        if r['status']!='ok': return 0
        m=r['mutants'][k[1]]; return int(m['detected']) if m['status']=='ok' else None
    out={'n_mutants':len(keys),'n_problems':len(pids),'run_error_units':sum(1 for c in C for k in keys if val(c,k) is None)}
    out['decomp']={c:{s:sum(1 for p in pids if st(c,p)==s) for s in ('usable','err','nopass')} for c in C}
    out['kill']={c:sum(val(c,k) or 0 for k in keys) for c in C}
    def tab(ks,pairs=PAIRS):
        t={};ps=[]
        for n,a,b in pairs:
            va=[val(a,k) or 0 for k in ks]; vb=[val(b,k) or 0 for k in ks]; N=len(ks)
            oa=sum(1 for x,y in zip(va,vb) if x and not y); ob=sum(1 for x,y in zip(va,vb) if y and not x)
            p=bs(min(oa,ob),oa+ob); ps.append(p)
            t[n]=dict(n=N,ka=sum(va),kb=sum(vb),ra=sum(va)/N,rb=sum(vb)/N,only_a=oa,only_b=ob,p=p,cia=wilson(sum(va),N),cib=wilson(sum(vb),N))
        for (n,*_),h in zip(pairs,holm(ps)): t[n]['holm']=h
        return t
    out['mutant_level']=tab(keys)
    out['no_cond_op']=tab([k for k in keys if cat[k]!='COND_OP'])
    out['n_no_cond_op']=sum(1 for k in keys if cat[k]!='COND_OP')
    pos=neg=0
    for k in keys:
        v=[val(c,k) or 0 for c in ('gen','genL','cod','codL')]; d=(v[3]-v[2])-(v[1]-v[0]); pos+=d>0; neg+=d<0
    out['rq3_mutant']=dict(coder_more=pos,general_more=neg,p=bs(min(pos,neg),pos+neg))
    # S1: units whose problem is USABLE in both compared conditions; S1c: only compiled (status ok) in both
    for nm,test in (('S1_usable',lambda c,p: st(c,p)=='usable'),('S1_compiled',lambda c,p: st(c,p)!='err')):
        t={};ps=[]
        for n,a,b in PAIRS:
            ks=[k for k in keys if test(a,k[0]) and test(b,k[0])]
            va=[val(a,k) or 0 for k in ks]; vb=[val(b,k) or 0 for k in ks]; N=len(ks)
            oa=sum(1 for x,y in zip(va,vb) if x and not y); ob=sum(1 for x,y in zip(va,vb) if y and not x)
            p=bs(min(oa,ob),oa+ob); ps.append(p); t[n]=dict(problems=len({k[0] for k in ks}),units=N,ra=sum(va)/N,rb=sum(vb)/N,only_a=oa,only_b=ob,p=p)
        for (n,*_),h in zip(PAIRS,holm(ps)): t[n]['holm']=h
        out[nm]=t
    # problem-level sign tests: S2 usable-both and 'invalid counts as 0' (all problems)
    def prate(c,p): ks=[k for k in keys if k[0]==p]; return sum(val(c,k) or 0 for k in ks)/len(ks)
    for nm,test in (('S2_usable_both',lambda a,b,p: st(a,p)=='usable' and st(b,p)=='usable'),('S2_compiled_both',lambda a,b,p: st(a,p)!='err' and st(b,p)!='err'),('P_all_invalid0',lambda a,b,p: True)):
        t={};ps=[]
        for n,a,b in PAIRS:
            d=[prate(b,p)-prate(a,p) for p in pids if test(a,b,p)]; up=sum(x>0 for x in d); dn=sum(x<0 for x in d)
            p_=bs(min(up,dn),up+dn); ps.append(p_); t[n]=dict(problems=len(d),b_higher=up,a_higher=dn,ties=len(d)-up-dn,p=p_)
        for (n,*_),h in zip(PAIRS,holm(ps)): t[n]['holm']=h
        out[nm]=t
    g=[(prate('codL',p)-prate('cod',p))-(prate('genL',p)-prate('gen',p)) for p in pids]
    pp=sum(x>0 for x in g); nn=sum(x<0 for x in g); out['rq3_problem']=dict(pos=pp,neg=nn,ties=len(g)-pp-nn,p=bs(min(pp,nn),pp+nn))
    # by type (all keys)
    bt={}
    for ct in sorted(set(cat.values())):
        ks=[k for k in keys if cat[k]==ct]
        bt[ct]={'n':len(ks),**{c:sum(val(c,k) or 0 for k in ks) for c in C}}
    out['by_type']=bt
    return out
res={}
for nm,ex in (('excl075',{'075'}),('incl075',set())):
    for rep in (0,1): res[f'{nm}_run{rep+1}']=run(rep,ex)
json.dump(res,open(R/OUT,'w'),indent=1,default=str)
for k,v in res.items():
    print('==',k,v['n_problems'],v['n_mutants'],'kill',v['kill'],'runerr',v['run_error_units']); print(' decomp',v['decomp'])
    for n,x in v['mutant_level'].items(): print('  ML',n,round(x['ra']*100,1),round(x['rb']*100,1),x['only_a'],x['only_b'],'p=%.2g holm=%.2g'%(x['p'],x['holm']))
    print('  RQ3 mut',v['rq3_mutant'],'prob',v['rq3_problem'])
    for s in ('S1_usable','S1_compiled'):
        print('  ',s,{n[:14]+n[-8:]:(x['problems'],x['units'],round(x['holm'],4)) for n,x in v[s].items()})
    for s in ('S2_usable_both','S2_compiled_both','P_all_invalid0'):
        print('  ',s,{n[:14]+n[-8:]:(x['problems'],x['b_higher'],x['a_higher'],round(x['holm'],3)) for n,x in v[s].items()})
    print('  noCOND n',v['n_no_cond_op'],{n[:14]+n[-8:]:round(x['holm'],4) for n,x in v['no_cond_op'].items()})
