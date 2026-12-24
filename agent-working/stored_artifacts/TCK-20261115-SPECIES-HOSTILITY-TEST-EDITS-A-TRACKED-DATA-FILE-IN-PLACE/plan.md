---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-SPECIES-HOSTILITY-TEST-EDITS-A-TRACKED-DATA-FILE-IN-PLACE
phase: done
date: 2026-12-24
tags: []
artifact_type: plan
---

# Plan

1. Copy the tracked folders of data/ to tmp_path, link config/, monkeypatch.chdir; reset the content singletons at teardown.
2. Keep both variants, the guard and the assertion; drop the restore and the repo cleanup; assert the tracked file is byte-identical.
