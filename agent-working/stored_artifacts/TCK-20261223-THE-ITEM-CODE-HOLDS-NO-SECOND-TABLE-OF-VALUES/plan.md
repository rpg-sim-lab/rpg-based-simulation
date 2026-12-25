---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261223-THE-ITEM-CODE-HOLDS-NO-SECOND-TABLE-OF-VALUES
artifact_type: plan
tags: []
---

# Plan

1. Empty the class-body table; drop the backup copy, so that `bootstrap({})` empties the table.
2. Import the registries at the top of the kernel module.
3. Build the fallback core table from the 20 fallback rows.
4. Test that the item code holds no values of its own; correct the docs.
