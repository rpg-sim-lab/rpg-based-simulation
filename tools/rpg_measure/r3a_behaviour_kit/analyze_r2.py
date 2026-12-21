import json,collections
rows=[('unit_selfmodel_pilot_seed456_200t','AGENCY'),('unit_selfmodel_pilot_seed123_200t','NARRATIVE'),('swamp_border_world_seed42_200t','ECONOMY')]
for key,pil in rows:
    print('=====',key,pil)
    for off in ([0] if 'swamp' not in key else [0]):
        res={}
        for arm,root in(('CONTROL','r3a-control-2'),('R3A','r3a-r3a-arm-2')):
            d=f'/data/vboxuser/{root}/out/cells/{key}__k{off}/'
            cj=json.load(open(d+'cell.json'))['row']['pillars'][pil]
            tag=collections.Counter(); tagd=collections.Counter(); et=collections.Counter(); etd=collections.Counter(); n=0; neg=0
            recs=[]
            for l in open(d+'quality_scores.jsonl'):
                r=json.loads(l)
                if r['pillar']!=pil: continue
                n+=1; recs.append(r)
                for t in r['tags']: tag[t]+=1; tagd[t]+=r['delta']
                et[r['event_type']]+=1; etd[r['event_type']]+=r['delta']
            res[arm]=(cj,n,tag,tagd,et,etd,recs)
            print(arm,'cell.json:',cj,'records',n,'delta_sum',round(sum(r['delta'] for r in recs),4))
        for what,i,j in(('tag',2,3),('event_type',4,5)):
            ks=sorted(set(res['CONTROL'][i])|set(res['R3A'][i]))
            for k in ks: print(f'  {what} {k}: count C={res["CONTROL"][i][k]} R={res["R3A"][i][k]} | delta C={res["CONTROL"][j][k]:.4f} R={res["R3A"][j][k]:.4f}')
        for arm in res:
            print(' ',arm,'records:',[(r['tick'],r['event_type'],r['entity_id'],r['delta'],r['tags']) for r in res[arm][6]][:25])
