---
status: authoritative
layer: mechanics
authority: P0
audience: developer
last_verified: 2026-09-25
---

# Regional Sovereignty & Governance

## 1. Sovereignty (Territorial Control)
Regional Sovereignty represents the authoritative ownership of a world region by a specific faction. It is a dynamic state driven by **Regional Influence**.

**A town is held by its own council** (item 8 stage 8d, owner 2026-12-02, #1045 7332882672; rule text in `docs/world_rules/institutions-politics/politics-authority.md`; divergence 2.286; `TCK-20261222-M1-ITEM-8-STAGE-8D-A-TOWN-IS-HELD-BY-ITS-OWN-COUNCIL`):
- A town region's owner is the faction its content declares for it (`controlling_faction` in `data/content/world/runtime_regions.yaml`), else `default_town_owner` in `data/content/defaults.yaml` (`town_council`). Every other region starts with no owner.
- A region taken back goes to the same holder. A region with no town goes to the default holder, never to the owner its content declares for it, which may be the faction it was taken back from.
- A region its own holder already has is not taken again.
- **Storage limit, not a rule of the world:** a region stores its owner as one of four legacy buckets, so a town cannot yet be declared for a faction stored as `MONSTER_HORDE` (for example `orc_clan`, `swamp_tribe`): the build refuses it. This ends with M2's typed owner.
- The amounts a treasury holds do not change: the council's purse starts with what the towns' purse started with. The hero guild keeps its own starting coin, unused, until stage 8e removes the faction.

### 1.1 Influence Dynamics
Influence is shifted through death-triggered events within a region:
- **Monster Death**: +1.0 influence toward the region's town-side holder.
- **Hero Death**: +1.0 Monster Horde Influence.
- **Stronghold Destruction**: +50.0 influence toward the region's town-side holder.

### 1.2 Ownership Thresholds
A region flips ownership when influence crosses specific boundaries:
- **Held by its council** (or the holder its content declares): Influence >= 50.0.
- **Monster Horde Control**: Influence <= -50.0.
- **Contested**: Between -50.0 and 50.0.

### 1.3 Territorial Effects
**Designed, not in effect.** Nothing in `src/` reads a region's owner when a monster spawns or a hazard does damage (checked 2026-12-23): `EnvironmentService.calculate_hazard_drain` reads the region's hazard level, calamity intensity and hazard kind, and no spawn code reads the owner. The last code near this table, the stronghold aura, was removed as dead (divergence 2.285). Every region runs at the "Contested" rates, whoever holds it.

| Ownership | Designed effect (not in effect) |
| :--- | :--- |
| **Its council** (the holder above) | 50% slower monster spawn rate; 50% lower hazard damage. |
| **Monster Horde** | 100% faster monster spawn rate; 100% higher hazard damage (Aura of Despair). |
| **Contested** | Normal rates. |

## 2. Governance (Economic Control)
Governance represents the extraction and utilization of resources by the regional owner.

### 2.1 Regional Taxation
Every `TAX_INTERVAL` (100 ticks), the regional owner extracts gold:
- **Entity Tax**: 2.0 Gold from every entity in a town.
- **Building Tax**: 10.0 Gold per functional town building.

### 2.2 Faction Vaults
Extracted gold is deposited into **Faction Vaults** in `AuthoritativeState.global_resources`:
- Key format: `faction_{id}_gold`.

### 2.3 Service Maintenance
Town services require gold from the Faction Vault to remain functional:
- **Maintenance Cost**: 5.0 Gold per building per tax tick.
- **Insolvency**: If the vault is empty, buildings become `functional=False`.
