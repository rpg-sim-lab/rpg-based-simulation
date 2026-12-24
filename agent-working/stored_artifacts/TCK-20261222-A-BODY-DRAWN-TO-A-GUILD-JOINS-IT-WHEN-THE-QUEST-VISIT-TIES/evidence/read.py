"""read.py DIR(prefix): the planner's five tables and four conditions. Written before the full run ended."""
import collections as C, glob, json, sys
P=sys.argv[1]; tot={}
for arm in ("base","head"):
    L=(json.loads(l) for l in open(f"{P}-{arm}/ticks.jsonl")); h=next(L); hall=lambda k:[(x,y) for n,x,y in h["buildings"] if n==k]
    f,=glob.glob(f"{P}-{arm}/cause/*.jsonl"); R=[json.loads(l) for l in open(f)]; cul={r["eid"]:r["culture"] for r in R if r["type"]=="body"}
    foot=[r for r in R if r["type"]=="footer"]; print("=====",arm,json.load(open(f"{P}-{arm}/metrics.json"))); print("record footer",{k:foot[0][k] for k in foot[0] if k not in("counts",)} if foot else "NONE"); 
    prev=h["start"]["bodies"]; mem=set(h["start"]["members"]); held={}; done={}; ever=set(); streak={}; goals={}; comp=C.Counter(); snap={}; alive={0:sum(b[0] for b in prev.values())}; new=[]; joined={}
    for r in L:
        t=r["tick"]; goals[t]={int(e):b[3] for e,b in prev.items()}
        for e,b in r["bodies"].items():
            if e not in prev: new.append((t,int(e),b[1],cul.get(int(e))))
            if b[3]!=held.get(e,(None,0))[0]: held[e]=(b[3],t)
            for pid,k in b[10]:
                if (e,pid) not in ever: ever.add((e,pid)); done[e,k]=t; comp[k]+=1
            if b[0]==0 and prev.get(e,[1])[0]==1: snap[int(e)]=(t,prev.get(e,b),streak.get(e),done.get((e,(prev.get(e) or b)[3])),int(e) in mem)
        for m in r["members"]: joined.setdefault(m,t)
        gone=set(prev)-set(r["bodies"])
        for e in gone:
            if prev[e][0]: snap[int(e)]=(t,prev[e],streak.get(e),done.get((e,prev[e][3])),int(e) in mem)
        mem=set(r["members"]); streak=dict(held); prev=r["bodies"]
        if t%500==0: alive[t]=sum(b[0] for b in prev.values())
    d=lambda b,k:min((max(abs(b[6]-x),abs(b[7]-y)) for x,y in hall(k)),default=None)
    deaths=[r for r in R if r["type"]=="death"]; print("alive",alive); print("joined",joined); print("arrivals",new)
    kills={}; rows=[]
    print("tick body role people cause killer(role,people,goal) member goal goal-held-ticks last-completed guildhall townhall hunger")
    for r in deaths:
        e=r["eid"]; t,b,hd,dn,m=snap.get(e,(None,[1]+[None]*10,None,None,None)); k=r.get("killer") or {}; ke=k.get("eid")
        gd=(r["tick"]-hd[1]) if hd and hd[1] and hd[0]==b[3] else 0
        stuck=b[3] is not None and gd>=500 and (dn is None or r["tick"]-dn>=500)
        rows.append(dict(t=r["tick"],e=e,cause=r["cause"],goal=b[3],gh=d(b,"guild_hall"),stuck=stuck,person=r["species"]=="human"))
        print(r["tick"],e,b[1],r["culture"],r["cause"],(ke,k.get("culture"),k.get("species"),goals.get(r["tick"],{}).get(ke)),"member" if m else "-",b[3],gd,dn,d(b,"guild_hall"),d(b,"town_hall"),round(r.get("hunger") or 0,1),"STUCK" if stuck else "")
    lootm=[r for r in R if r["type"] in("loot","meal") and "corpse" in json.dumps(r).lower()]; print("loot or meals from corpses",len(lootm)); [print("  ",json.dumps(x)[:300]) for x in lootm[:15]]
    print("meals",sum(r["type"]=="meal" for r in R),"starvation deaths",[r["eid"] for r in deaths if "STARV" in r["cause"].upper() or "HUNGER" in r["cause"].upper()]); print("causes",C.Counter(r["cause"] for r in deaths)); print("killers",C.Counter((r.get("killer") or {}).get("culture") for r in deaths)); print("completed goals",comp.most_common(12))
    guildish=[x for x in rows if x["goal"] in("guild","guild_join") or (x["gh"] is not None and x["gh"]<=5)]
    tot[arm]=dict(n=len(rows),guild=[(x["t"],x["e"],x["goal"],x["gh"]) for x in guildish],causes=C.Counter(x["cause"] for x in rows),stuck=[(x["t"],x["e"],x["goal"]) for x in rows if x["stuck"]])
b,h=tot["base"],tot["head"]; print("\nCONDITIONS")
print("(a) near hall or on a guild goal: base",b["guild"],"head",h["guild"],"->",len(h["guild"])>=2 and len(h["guild"])>len(b["guild"]))
print("(b) head causes base lacks",{c:n for c,n in h["causes"].items() if c not in b["causes"]},"->",any(n>=3 for c,n in h["causes"].items() if c not in b["causes"]))
print("(c) people killed or eaten as food: read the corpse rows above")
x=h["n"]-b["n"]; print("(d) extra head deaths",x,"stuck base",b["stuck"],"head",h["stuck"],"->",x>0 and 2*len(h["stuck"])>=x)
