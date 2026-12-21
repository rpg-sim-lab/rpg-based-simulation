import json,collections,sys
rows=[json.loads(l) for l in open('/data/vboxuser/r3a-evidence/extract.jsonl')]
A=collections.defaultdict(dict)
for r in rows: A[r['arm']][(r['key'],r['k'])]=r
C,R=A['CONTROL'],A['R3A']; assert set(C)==set(R) and len(C)==137
print('max ticks',max(r['ticks'] for r in rows),'min',min(r['ticks'] for r in rows))
TPD=2400
def kinds(r):
    km={}; conf=0
    def put(i,k):
        nonlocal conf
        if i is None or k is None: return
        if i in km and km[i]!=k: conf+=1
        km[i]=k
    init=collections.defaultdict(list)
    for t,ty,eid,p in r['ev']:
        if ty=='combat_initiated': init[(t,eid)].append(p['attacker_id'])
    for t,ty,eid,p in r['ev']:
        if ty=='body_died': put(eid,p['kind'])
        if ty=='combat_engagement_started':
            put(eid,p['d'])
            ids=init.get((t,eid),[])
            if len(set(ids))==1: put(ids[0],p['a'])
    return km,conf
def hunger(r):
    h=collections.Counter()
    for t,ty,eid,p in r['ev']:
        day=(t-1)//TPD
        if ty=='hunger_starving_entered': h[(day,'starving_crossings')]+=1
        elif ty=='hunger_weakened_entered': h[(day,'weakened_crossings')]+=1
        elif ty=='body_died':
            h[(day,'starvation_deaths' if str(p['cause']).upper().startswith('STARV') else 'other_deaths')]+=1
        elif ty=='meal_eaten': h[(day,'meals')]+=1; h[(day,'hunger_drop_sum')]+=p['drop']
        elif ty=='rpg_gate_ledger_tally':
            s=p['starving']; h[(0,'ledger_starving_ticks')]+=sum(s['starving_ticks'].values()); h[(0,'ledger_body_ticks')]+=sum(s['body_ticks'].values())
            h[(0,'ledger_meals')]+=sum(s['meals'].values()) if isinstance(s['meals'],dict) else 0
            h[(0,'ledger_hunger_drops')]+=sum(p['hunger_drops'].values()) if p['hunger_drops'] else 0
            pop=p['population']; 
            if pop:
                first=pop[sorted(pop,key=int)[0]]; h[(0,'living_at_start_ledger')]+=sum(first.values())
    return h
H={a:collections.Counter() for a in('CONTROL','R3A')}
percell={}
for a,D in(('CONTROL',C),('R3A',R)):
    for k,r in D.items():
        h=hunger(r); percell[(a,k)]=h
        for x,v in h.items(): H[a][x]+=v
print('== R1a  (sums over 137 cells; all cells < 1 day so day index 0 only) ==')
names=sorted({n for a in H for (d,n) in H[a]}); days=sorted({d for a in H for (d,n) in H[a]})
for d in days:
    for n in names:
        c,r=H['CONTROL'][(d,n)],H['R3A'][(d,n)]
        print(f'day{d} {n:24s} CONTROL={c:.4f} R3A={r:.4f} diff={r-c:+.4f}')
print('cells where any hunger metric differs:')
for k in sorted(C):
    dc,dr=percell[('CONTROL',k)],percell[('R3A',k)]
    dif={f'{n}@d{d}':(dc[(d,n)],dr[(d,n)]) for (d,n) in set(dc)|set(dr) if abs(dc[(d,n)]-dr[(d,n)])>1e-9}
    if dif: print(' ',k,{n:(round(a,3),round(b,3)) for n,(a,b) in sorted(dif.items())})
# R1b
print('== R1b ==')
def pairs(r):
    km,conf=kinds(r); kill=collections.Counter(); eat=collections.Counter(); eatgrp=collections.Counter(); unk=collections.Counter()
    for t,ty,eid,p in r['ev']:
        if ty=='entity_killed':
            kill[(km.get(p['killer_id'],'?'),km.get(eid,'?'))]+=1
        if ty=='meal_eaten' and 'CORPSE_FOOD' in p['sources']:
            eat[(km.get(eid,'?'),'corpse(kind not in event)')]+=1
    return kill,eat,conf
K={a:collections.Counter() for a in H}; E={a:collections.Counter() for a in H}; conf=collections.Counter()
for a,D in(('CONTROL',C),('R3A',R)):
    for k,r in D.items():
        kl,ea,cf=pairs(r); K[a]+=kl; E[a]+=ea; conf[a]+=cf
print('kind-map conflicts',dict(conf))
for title,X in(('KILL killer->victim',K),('EAT (CORPSE_FOOD meals) eater->corpse',E)):
    print(title)
    for p in sorted(set(X['CONTROL'])|set(X['R3A'])):
        print(f'  {p[0]} -> {p[1]}: CONTROL={X["CONTROL"][p]} R3A={X["R3A"][p]} diff={X["R3A"][p]-X["CONTROL"][p]:+d}')
    print('  total', sum(X['CONTROL'].values()), sum(X['R3A'].values()))
# death victim kinds
V={a:collections.Counter() for a in H}
for a,D in(('CONTROL',C),('R3A',R)):
    for r in D.values():
        for t,ty,eid,p in r['ev']:
            if ty=='body_died': V[a][(p['kind'],p['cause'])]+=1
print('body_died by victim kind,cause')
for p in sorted(set(V['CONTROL'])|set(V['R3A'])): print(' ',p,V['CONTROL'][p],V['R3A'][p],V['R3A'][p]-V['CONTROL'][p])
# R1c
print('== R1c ==')
diff=[k for k in sorted(C) if C[k]['hash']!=R[k]['hash']]
print(len(diff),'differ;',len(C)-len(diff),'same')
wk=collections.defaultdict(list)
for k in diff: wk[k[0]].append(k[1])
same=[k for k in sorted(C) if C[k]['hash']==R[k]['hash']]
sk=collections.defaultdict(list)
for k in same: sk[k[0]].append(k[1])
for w in sorted(wk): print('DIFF',w,wk[w],'| same offsets:',sk.get(w,[]))
