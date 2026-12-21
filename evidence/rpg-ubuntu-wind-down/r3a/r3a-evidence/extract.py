"""Stream each cell's simulation_events.jsonl (read-only, from runs.tar.gz) and keep the events R1/R2 need."""
import tarfile,json,glob,os,sys
KEEP={'meal_eaten','body_died','entity_killed','combat_initiated','combat_engagement_started','combat_damage',
 'hunger_weakened_entered','hunger_starving_entered','demographic_birth','rpg_gate_ledger_tally','death_ledger_tally','starvation_channel_tally'}
out=open('/data/vboxuser/r3a-evidence/extract.jsonl','w')
for arm,root in (('CONTROL','r3a-control-2'),('R3A','r3a-r3a-arm-2')):
  for cd in sorted(glob.glob(f'/data/vboxuser/{root}/out/cells/*')):
    cell=os.path.basename(cd); cj=json.load(open(cd+'/cell.json'))
    ev=[]
    t=tarfile.open(cd+'/runs.tar.gz')
    for m in t.getmembers():
      if m.name.endswith('simulation_events.jsonl'):
        for l in t.extractfile(m):
          d=json.loads(l)
          if d['event_type'] in KEEP:
            p=d['payload']
            if d['event_type'] in('combat_engagement_started',):
              p={'a':p['attacker_snapshot'].get('species_id'),'d':p['defender_snapshot'].get('species_id')}
            ev.append([d['tick'],d['event_type'],d['entity_id'],p])
    out.write(json.dumps({'arm':arm,'cell':cell,'key':cj['key'],'k':cj['k'],'ticks':cj['ticks'],'hash':cj['row']['end_state_hash'],'ev':ev})+'\n')
