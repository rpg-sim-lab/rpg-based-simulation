import json,os,collections
S='/data/vboxuser/tmp/tighten/';F='codebase/baselines/code_health_exceptions.jsonl'
hold=set(open(S+'hold.txt').read().split())
R=lambda p:[l for l in open(p).read().splitlines()]
key=lambda l:tuple(json.loads(l)[k] for k in('file','symbol','tool','rule'))
main=R(S+'main.jsonl'); tool=R(S+'tool.jsonl')
mk=[key(l) for l in main]; assert len(set(mk))==len(mk)
T={key(l):l for l in tool}; assert set(T)<=set(mk)
assert [k for k in mk if k in T]==[key(l) for l in tool],'order'
out=[]; n=collections.Counter(); rem=[]
for l in main:
    k=key(l); t=T.get(k)
    if t==l: n['same']+=1; out.append(l); continue
    if k[0] in hold: n['held']+=1; n['held, would fall' if t else 'held, would go']+=1; out.append(l); continue
    if t is None: n['removed']+=1; rem.append(k); continue
    a,b=json.loads(l),json.loads(t); d={x for x in a if a[x]!=b[x]}|(set(a)^set(b))
    assert d<={'value','ceiling'} and b['ceiling']<=a['ceiling'],(k,d)
    n['lowered']+=1; n['sum']+=a['ceiling']-b['ceiling']; out.append(t)
open(F,'w').write("\n".join(out)+"\n"); print(len(main),len(out),dict(n))
