---
status: active
layer: architecture
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES
phase: inprogress
date: 2027-01-02
tags: [architecture, rendering]
---

# Plan: names and aliases in the export

## Steps
1. Record `runtime_names` (new file `contracts/names.py` of the store): `record_type`, `schema_version` 1, `catalog_id`, `release_id`, `registry_hash`, and `entries` sorted by key. One entry per registry key: `visual_key`, `aliases` (sorted, may be empty), and, only when the registry has them, `label`, `safety_class`, `fallback`. Keys unique, aliases unique over the whole file, no alias equal to a key.
2. New module `names.py` of the store: the bytes of `names.json` from the loaded registry, as `canonical_json`. Pure: no file access.
3. `export_runtime(..., names: bool = False)` and the switch `--names`. Without it nothing changes, not a byte.
4. Size bound: the record uses `MAX_REGISTRY_BYTES` (the file holds a part of the registry), with a row of the measured size in the budgets page.
5. Docs: store contract (the command table, a short section on `names.json`, rule point 4 and the known gap closed), store README if it lists the switches.

## Not done
No new bound constant, no registry edit, no release, no web code.

## Scope guards
The file lists ALL registry keys, also those without a picture in the release: the client sees from the manifest whether a picture exists and from this file what to show instead.
