import tarfile,json,glob,collections,sys
ty=collections.Counter(); keys={}
for arm in ['r3a-control-2','r3a-r3a-arm-2']:
  for p in sorted(glob.glob(f'/data/vboxuser/{arm}/out/cells/*/runs.tar.gz')):
    t=tarfile.open(p)
    for m in t.getmembers():
        if m.name.endswith('simulation_events.jsonl'):
            for l in t.extractfile(m):
                d=json.loads(l); e=d['event_type']; ty[e]+=1
                keys.setdefault(e,(d['payload'] and sorted(d['payload'])))
for e,n in ty.most_common(): print(n,e,keys[e])
