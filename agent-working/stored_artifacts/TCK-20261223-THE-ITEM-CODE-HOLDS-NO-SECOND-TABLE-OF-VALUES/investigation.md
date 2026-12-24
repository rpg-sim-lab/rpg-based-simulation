---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES
artifact_type: investigation
tags: []
---

# Investigation

- The content was already loaded when a kernel was constructed, through the event recorder's imports, so no tick read the table in the item code. Only a state built between importing the kernel and constructing it saw the old values.
- The 20 fallback rows in the registries equal the content in every field.
- `ItemRegistry.bootstrap` still sets the attack, defence or healing number of eight items by id; not changed here.
