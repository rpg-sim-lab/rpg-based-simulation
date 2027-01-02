---
ticket_id: TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER
artifact_type: investigation
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Investigation: the viewer runs on a normal computer
- System: Windows (rpg-private#2 8307454578). The seats' host is a virtual machine without a screen or graphics card; the owner reviews in Windows from now on.
- Godot builds a Windows program on Linux with its export templates (1.35 GB for all systems). The seats' host has about 8 GB free and workers need that, so the build belongs on GitHub, where the download costs nothing and the owner can fetch the result by himself.
- SHA-512 of `Godot_v4.8-stable_export_templates.tpz`, from the release's own list: `1a9f118018565249d83751c9278940b08c1c00bf5c02951a55741a122cefed497fe7178832ec3818b3887f7adab03b0e4f07b0526080325292d2a08679f7e307`. The file is a zip; only `templates/windows_release_x86_64.exe` and `templates/version.txt` are needed.
- `viewer/art/export` holds a `.gdignore`, so Godot does not pack it. `MapView.ART_FOLDER` is `res://art/export`. Pictures are read as bytes, never imported: they may lie beside the program.
- JSON files (`data/`, `core/data/`) are not resources: they are packed only when the preset's filter names them.
- Nightly records: `nightly-batch.yml` uploads `nightly-batch-review-records-<world>` (under 1 MB each, kept 14 days). A download from GitHub needs a login.
- A build for a pull request is offered by the same run, so the owner can try a viewer before he merges it.
- An unsigned program gives a Windows warning at the first start ("More info", "Run anyway"). Signing is out of scope.
