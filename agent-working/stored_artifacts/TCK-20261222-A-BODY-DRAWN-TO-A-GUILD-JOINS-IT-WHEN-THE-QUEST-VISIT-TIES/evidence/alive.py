import collections as C, glob, json, re, statistics as S
L="/data/vboxuser/guild-join-c-longrun/"
D={"ref":L+"ref-51399336349","new":L+"new-51402597749"}
for w in ("urban_political","crowded_frontier","frontier_living_world"):
    out={}
    for a,p in D.items():
        for s in range(42,50):
            f,=glob.glob(f"{p}/*records*/*rpg-gate-{w}-s{s}-*.jsonl"); R=[json.loads(l) for l in open(f)]
            b={r["eid"]:r["tick"] for r in R if r["type"]=="body"}; d={r["eid"]:r["tick"] for r in R if r["type"]=="death"}
            n=lambda t:sum(1 for e,x in b.items() if x<=t and d.get(e,10**9)>t)
            out[a,s]=(round(S.mean(n(t) for t in range(100,5001,100)),2),n(1),n(1000),n(5000))
    print(w,"alive_avg over ticks 100..5000; start, at 1000, at 5000")
    for s in range(42,50): print(" ",s,"ref",out["ref",s],"new",out["new",s],"diff",round(out["new",s][0]-out["ref",s][0],2))
    x=[out["new",s][0]-out["ref",s][0] for s in range(42,50)]
    print("  mean ref",round(S.mean(out["ref",s][0] for s in range(42,50)),2),"new",round(S.mean(out["new",s][0] for s in range(42,50)),2),"mean diff",round(S.mean(x),2),"sd",round(S.stdev(x),2),"down in",sum(v<0 for v in x))
