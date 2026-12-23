# over-approximating reach: can a test file, through any import (top-level or inside a function) of src/tools/tests modules, reach src.core.items?
import ast,glob,collections,re,json
def name(f): return f[:-3].replace('/','.').removesuffix('.__init__')
files=[f for r in('src','tools','tests') for f in glob.glob(r+'/**/*.py',recursive=True)]
mods={name(f):f for f in files}; dep={}
for m,f in mods.items():
    t=ast.parse(open(f,errors='ignore').read()); s=set()
    for n in ast.walk(t):
        if isinstance(n,ast.Import): s|={a.name for a in n.names}
        elif isinstance(n,ast.ImportFrom):
            b=n.module or ''
            if n.level:
                p=m.split('.') if f.endswith('__init__.py') else m.split('.')[:-1]; p=p[:len(p)-n.level+1]; b='.'.join(p+([b] if b else []))
            s.add(b); s|={b+'.'+a.name for a in n.names}
        elif isinstance(n,ast.Call) and getattr(n.func,'attr',getattr(n.func,'id',''))=='import_module' and n.args and isinstance(n.args[0],ast.Constant): s.add(str(n.args[0].value))
        elif isinstance(n,ast.Constant) and isinstance(n.value,str) and re.fullmatch(r'(src|tools)\.[\w.]+',n.value): s.add(n.value); s.add(n.value.rpartition('.')[0])
    dep[m]={x for x in s if x in mods}|{'.'.join(x.split('.')[:i]) for x in s if x in mods for i in range(1,x.count('.')+1) if '.'.join(x.split('.')[:i]) in mods}
def clo(m):
    seen={m};q=[m]
    while q:
        for y in dep[q.pop()]:
            if y not in seen: seen.add(y);q.append(y)
    return seen
ENG={'src.engine.kernel','src.engine.pipeline','src.engine.apply'}
out=[]
for m,f in sorted(mods.items()):
    b=f.split('/')[-1]
    if f.startswith('tests/') and b.startswith('test_'):
        c=clo(m)
        if 'src.core.items' in c: out.append((f,bool(ENG&c),bool(ENG&dep[m]) or any(d.startswith('tests.') and ENG&dep[d] for d in dep[m])))
g=lambda f:'/'.join(f.split('/')[:3]) if f.startswith(('tests/unit','tests/integration')) else '/'.join(f.split('/')[:2])
print('reach items',len(out),'reach engine',sum(e for _,e,_ in out),'direct engine',sum(d for *_,d in out))
C=collections.Counter(g(f) for f,_,_ in out); D=collections.Counter(g(f) for f,_,d in out if d)
for k,v in C.most_common(): print(f'{v:5d} {D[k]:5d} {k}')
open('reach.txt','w').write('\n'.join(f for f,_,_ in out))
open('direct.txt','w').write('\n'.join(f for f,_,d in out if d))
