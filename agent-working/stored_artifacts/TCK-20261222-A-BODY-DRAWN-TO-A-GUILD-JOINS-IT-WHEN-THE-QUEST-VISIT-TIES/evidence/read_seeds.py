"""read_seeds.py: the planner's rule of 12-24 12:25. Written before any seed run."""
import collections as C, glob, json
D="/data/vboxuser/guild-join-c-final/five-k/"; T=1500
def arm(p):
    L=(json.loads(l) for l in open(p+"/ticks.jsonl")); h=next(L); hall=[(x,y) for n,x,y in h["buildings"] if n=="guild_hall"]
    f,=glob.glob(p+"/cause/*.jsonl"); R=[json.loads(l) for l in open(f)]; ft=[r for r in R if r["type"]=="footer"][0]; assert not ft["dropped"] and not ft["unknown_deaths"],ft
    prev=h["start"]["bodies"]; pos={}; mem={}; al=[]; end=None; n=0
    for r in L:
        if r["tick"]>T: break
        n+=1
        for e in prev:
            if prev[e][0] and not r["bodies"].get(e,[0])[0]: b=prev[e]; pos[int(e)]=(min((max(abs(b[6]-x),abs(b[7]-y)) for x,y in hall),default=None),b[3])
        for m in r["members"]: mem.setdefault(m,r["tick"])
        prev=r["bodies"]; end=r["tick"]
        if end%100==0: al.append(sum(b[0] for b in prev.values()))
    assert n==T==end
    d={r["eid"]:r for r in R if r["type"]=="death" and r["tick"]<=T}; assert set(d)==set(pos),(set(d)^set(pos))
    return dict(d=d,pos=pos,mem=mem,alive=sum(al)/len(al),start=json.dumps(h["start"]["bodies"],sort_keys=True),end=sum(b[0] for b in prev.values()),hall=hall)
def fate(a,e): r=a["d"].get(e); return "lives" if r is None else f"dies {r['tick']} by {(r.get('killer') or {}).get('culture')}"
diffs=[]; ups=0; starts=set(); print("seed | non-bandit deaths base head diff | scouts killed base head | average alive base head | alive at 1500 base head | starved base head | joined | members dead (within 5 of hall)")
det=[]; mm=C.Counter()
for s in [42]+list(range(43,51)):
    p=[D+(f"full-{a}" if s==42 else f"seeds/{s}-1500-{a}") for a in("base","head")]; b,h=map(arm,p); assert b["start"]==h["start"]; starts.add(b["start"])
    c=lambda a:sum(r["culture"]!="bandit_company" for r in a["d"].values()); k=lambda a:len(a["d"])-c(a); st=lambda a:sum("STARV" in r["cause"].upper() or "HUNGER" in r["cause"].upper() for r in a["d"].values())
    x=c(h)-c(b); dead=[e for e in h["mem"] if e in h["d"]]; near=[e for e in dead if h["pos"][e][0] is not None and h["pos"][e][0]<=5]
    print(s,"|",c(b),c(h),f"{x:+d}","|",k(b),k(h),"|",round(b["alive"],2),round(h["alive"],2),"|",b["end"],h["end"],"|",st(b),st(h),"|",len(h["mem"]),"|",len(dead),f"({len(near)})","  NOT COUNTED" if s==42 else "")
    if b["mem"]: print("  base has members",b["mem"])
    if s!=42: diffs.append(x); ups+=x>0; mm.update(joined=len(h["mem"]),head_dead=len(dead),near=len(near),same_dead_on_base=sum(e in b["d"] for e in h["mem"]))
    det.append(f"seed {s} causes base {dict(C.Counter(r['cause'] for r in b['d'].values()))} head {dict(C.Counter(r['cause'] for r in h['d'].values()))} NEW {sorted({r['cause'] for r in h['d'].values()}-{r['cause'] for r in b['d'].values()})}; killers of non-bandits base {dict(C.Counter((r.get('killer') or {}).get('culture') for r in b['d'].values() if r['culture']!='bandit_company'))} head {dict(C.Counter((r.get('killer') or {}).get('culture') for r in h['d'].values() if r['culture']!='bandit_company'))}")
    for e,t in h["mem"].items(): det.append(f"   member {e} joined {t}: head {fate(h,e)}"+(f", {h['pos'][e][0]} tiles from the guild hall, goal {h['pos'][e][1]}" if e in h["d"] else "")+f"; base {fate(b,e)}")
print("\n".join(det)); print("distinct starts",len(starts),"of 9"); print("members, seeds 43-50",dict(mm))
m=sum(diffs)/8; print("diffs",diffs,"mean",m,"up",ups,"->","UP" if m>=2 and ups>=6 else "NOT UP" if m<2 and ups<=5 else "UNCLEAR")
