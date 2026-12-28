"""Paper calculation of the level-up point rule. No src import; its random draws are not the game's own."""
import math, random, statistics as st
BASE={"strength":5,"vitality":5}; ORDER=["strength","vitality"]; TOTAL=10
W=dict(temper=0.6,taste=0.5,chance=0.15,fights=0.3,wounds=0.3)
WITS={"small":dict(kind=1,temper=0,taste=0.5,life=0),"medium":dict(kind=.5,temper=1,taste=1,life=.5),"large":dict(kind=.25,temper=1,taste=1,life=1)}
FLOOR=0.2; HEIGHT=3
def terms(b):
    k=WITS[b["wits"]]; t=b.get("taste",(0,0)); f=b.get("fights",0); w=min(1,b.get("wounds",0)/3); br=2*b["bravery"]-1
    s={"kind":k["kind"]*b.get("kind",0),"temper":k["temper"]*W["temper"]*br,"taste":k["taste"]*W["taste"]*t[0],"fights":k["life"]*W["fights"]*f,"wounds":-k["life"]*W["wounds"]*w}
    v={n:-x for n,x in s.items()}; v["kind"]=k["kind"]*b.get("kind_v",0); v["taste"]=k["taste"]*W["taste"]*t[1]
    return s,v
def level(b,cur,chance):
    s,v=terms(b); x={"strength":sum(s.values())+chance[0],"vitality":sum(v.values())+chance[1]}
    w={a:BASE[a]*max(FLOOR,1+x[a])*min(1,HEIGHT*cur[o]/cur[a]) for a,o in(("strength","vitality"),("vitality","strength"))}
    n=dict.fromkeys(ORDER,0)
    for _ in range(TOTAL):
        a=max(ORDER,key=lambda a:(w[a]/(n[a]+.5),-ORDER.index(a))); n[a]+=1
    d=sorted(((abs(s[k]-v[k]),k,"strength" if s[k]>v[k] else "vitality") for k in s),reverse=True)
    top=None if n["strength"]==n["vitality"] else max(ORDER,key=n.get)  # only reasons that agree with the result
    return n,[(k,a) for m,k,a in d if m>=.1 and top in(None,a)][:2] or ["kind"]
def grow(b,L=5,rng=None):
    cur={"strength":5,"vitality":5}; per=[]
    for _ in range(L):
        c=(0,0) if rng is None else tuple(W["chance"]*(2*rng.random()-1) for _ in ORDER)
        n,r=level(b,cur,c); per.append(n["strength"])
        for a in ORDER: cur[a]+=n[a]
    return cur,per,r
# control: today's split
bad=0
for i in range(1001):
    b=i/1000; today=math.floor(5*(1+.6*(2*b-1))+.5)
    cur,per,_=grow(dict(wits="medium",bravery=b))
    bad+=any(p!=today for p in per)
print("control mismatches of 1001:",bad)
print("small wits, no taste:",grow(dict(wits="small",bravery=.9))[0])
R=random.Random(1); u=lambda:2*R.random()-1
for wits in("medium","small"):
    for br in(.5,.8):
        d=[]
        for _ in range(20000):
            x=[grow(dict(wits=wits,bravery=br,taste=(u(),u())),rng=R)[0]["strength"] for _ in(0,1)]; d.append(abs(x[0]-x[1]))
        print(wits,br,"brothers diff median",st.median(d),"share>=5",sum(i>=5 for i in d)/len(d),"0-1:",sum(i<2 for i in d)/len(d))
allS=[grow(dict(wits="medium",bravery=R.random(),taste=(u(),u()),fights=u(),wounds=R.choice([0,0,1,2,3])),rng=R)[0]["strength"]-5 for _ in range(20000)]
q=st.quantiles(allS,n=10); print("all medium bodies strength points of 50, deciles",q,"min/max",min(allS),max(allS))
E={"guard who wins":dict(wits="medium",bravery=.8,taste=(.3,-.2),fights=.8,wounds=0),
"merchant often hurt":dict(wits="medium",bravery=.25,taste=(-.1,.4),fights=-.7,wounds=2),
"troll":dict(wits="small",kind=.3,bravery=.9,taste=(.6,-.4)),
"brother A":dict(wits="medium",bravery=.5,taste=(.6,-.2)),"brother B":dict(wits="medium",bravery=.5,taste=(-.3,.5)),
"dragonkin hurt":dict(wits="large",bravery=.8,taste=(0,0),fights=-.7,wounds=3)}
for n,b in E.items():
    c,p,r=grow(b); print(n,c,p,"atk +%.1f hp +%d def +%.1f"%((c["strength"]-5)*.5,(c["vitality"]-5)*2,(c["vitality"]-5)*.3),r)
