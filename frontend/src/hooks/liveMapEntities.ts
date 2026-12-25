import type { EntitySlim, WireEntitySlim } from '@/types/api';

/** One per-tick delta (ReadModelCache.compute_tick_delta): a body that died is in `removed`, once. */
export interface EntityDelta {
  tick: number;
  changed: WireEntitySlim[];
  removed: number[];
}

/** One body of the paged entity list (StatePresenter.present_entity_summary), the fields the map reads. */
export interface EntitySummary {
  id: number;
  kind: string;
  occupation?: string;
  species?: string | null;
  size?: string | null;
  position: [number, number];
  combat: { hp: number; max_hp: number; alive: boolean; range: number };
  identity: { faction_name: string; level: number };
}

export interface EntityPage {
  entities: EntitySummary[];
  total: number;
  offset: number;
  limit: number;
}

/** The page size the first load asks for; the server caps a page at its own MAX_ENTITY_PAGE. */
export const FIRST_LOAD_PAGE_SIZE = 500;

export function wireToSlim(upd: WireEntitySlim): EntitySlim {
  // present_entity_slim never sends state/loot_progress/loot_duration — '' never
  // matches 'LOOTING', so this default stays inert, not a fabricated value.
  return {
    ...upd,
    state: upd.state ?? '',
    tier: upd.tier ?? 0,
    combat_target_id: upd.combat_target_id ?? null,
    loot_progress: upd.loot_progress ?? 0,
    loot_duration: upd.loot_duration ?? 0,
  };
}

/** The slim record a delta would send for this body, built from its list summary. */
export function summaryToSlim(s: EntitySummary): EntitySlim {
  // occupation, species and size ride along as a delta's record carries them (not in the EntitySlim type)
  const wire = {
    id: s.id,
    kind: s.kind,
    occupation: s.occupation,
    species: s.species,
    size: s.size,
    x: s.position[0],
    y: s.position[1],
    hp: s.combat.hp,
    max_hp: s.combat.max_hp,
    level: s.identity.level,
    faction: s.identity.faction_name,
    weapon_range: s.combat.range,
  };
  return wireToSlim(wire);
}

/**
 * Every living body, read page by page from the paged entity list (one summary message cannot
 * carry every body). Throws if any page fails, so a caller never draws a partial map as if whole.
 */
export async function loadLivingBodies(fetchPage: (offset: number, limit: number) => Promise<EntityPage>): Promise<EntitySlim[]> {
  const bodies: EntitySlim[] = [];
  let offset = 0;
  for (;;) {
    const page = await fetchPage(offset, FIRST_LOAD_PAGE_SIZE);
    if (!Array.isArray(page.entities)) throw new Error('entity page has no entities list');
    for (const s of page.entities) {
      if (s.combat.alive) bodies.push(summaryToSlim(s));
    }
    offset += page.entities.length;
    if (page.entities.length === 0 || offset >= page.total) return bodies;
  }
}

/** Applies deltas in arrival order: a removed body goes, a changed body is upserted. */
export function applyDeltas(prev: EntitySlim[], deltas: EntityDelta[]): EntitySlim[] {
  const entMap = new Map(prev.map(e => [e.id, e]));
  for (const delta of deltas) {
    for (const id of delta.removed) entMap.delete(id);
    for (const upd of delta.changed) entMap.set(upd.id, wireToSlim(upd));
  }
  return Array.from(entMap.values());
}
