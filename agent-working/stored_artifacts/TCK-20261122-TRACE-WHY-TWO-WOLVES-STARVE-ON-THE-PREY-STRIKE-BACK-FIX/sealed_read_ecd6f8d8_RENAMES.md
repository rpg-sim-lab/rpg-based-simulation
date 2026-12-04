---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261122-TRACE-WHY-TWO-WOLVES-STARVE-ON-THE-PREY-STRIKE-BACK-FIX
date: 2026-12-04
tags: []
---

# Sealed #992 wolf-starvation read: where each file is stored, and how to re-check the seal

`sealed_read_ecd6f8d8/` holds a byte copy of all 48 files of the transit copy `agent-working/transfer/wolfstarve-992-ecd6f8d8/` at commit 87849eb3cf0e8f05e67d30caaabdb5927b817dca (never merged), in the same folder layout. No file content was changed. The original run directory is `run/wolf/`; its `SHA256SUMS` (41 entries) has sha256 `fd4aae34920324ccc066b2ef1f0a90dbd63ea0e9f446ec1eb4660ea370494699`, equal to the seal line in `SHA256SUMS.seal.log` (`SEAL fd4aae34920324ccc066b2ef1f0a90dbd63ea0e9f446ec1eb4660ea370494699 22:17:17`).

`.gitignore` drops `*.json` under `agent-working/stored_artifacts/` (except `manifest.json`) and `*.log` everywhere. Following the repo's `.txt` twin convention (`tests/visual_assets/test_stored_evidence_tracked.py`), each such file is stored under its original name plus `.txt`, byte for byte. That is 32 of the 48 files; the other 16 keep their names. The sha256 of every stored file equals the sha256 of the original blob at 87849eb3c (checked when copied).

Re-check: in `sealed_read_ecd6f8d8/run/wolf/`, run `sha256sum SHA256SUMS` (expect fd4aae34…), then check the 41 entries with each `.json`/`.log` name read as `<name>.txt` (except the eight `manifest.json`, stored under their own names), for example:

```
sed -E '/manifest\.json$/! s/\.(json|log)$/.\1.txt/' SHA256SUMS | sha256sum -c
```

## Renamed files (original path under the transit folder -> stored path under `sealed_read_ecd6f8d8/`, sha256 of both)

| original | stored | sha256 |
|---|---|---|
| `run/wolf/SHA256SUMS.seal.log` | `run/wolf/SHA256SUMS.seal.log.txt` | `9f0f97f3956cabfa836faee20a5e2f7bb0cc70a4750333e97ee16292cf2cce52` |
| `run/wolf/cell_validity.json` | `run/wolf/cell_validity.json.txt` | `2971d9d38c833fc8f1b399e09d88463dc71c65b006186b821a0d71e0796df5ae` |
| `run/wolf/cells/base__frontier_living_world__s42__plain.exit.json` | `run/wolf/cells/base__frontier_living_world__s42__plain.exit.json.txt` | `958f5593dc4d4fc297573d704d5c29297bcb16f630a40cdb72fa006c8cda0b61` |
| `run/wolf/cells/base__frontier_living_world__s42__plain.json` | `run/wolf/cells/base__frontier_living_world__s42__plain.json.txt` | `908618e72462c2feac315bf6e3753a63785540b945d47993bf4d6273194f5717` |
| `run/wolf/cells/base__frontier_living_world__s42__spy.exit.json` | `run/wolf/cells/base__frontier_living_world__s42__spy.exit.json.txt` | `1870642937e6c3e91c1c29976cfadd38e2bacff99eb1f22d09596af8c4b703e9` |
| `run/wolf/cells/base__frontier_living_world__s42__spy.json` | `run/wolf/cells/base__frontier_living_world__s42__spy.json.txt` | `98a1e34d422fd84da5da3970eec4f5b327fba3872110e3207850caf26a96f43f` |
| `run/wolf/cells/base__frontier_living_world__s45__plain.exit.json` | `run/wolf/cells/base__frontier_living_world__s45__plain.exit.json.txt` | `b521b57558f5986b26d6b1846db145e13a14c784eb0c8d0df2439bb049e28ef5` |
| `run/wolf/cells/base__frontier_living_world__s45__plain.json` | `run/wolf/cells/base__frontier_living_world__s45__plain.json.txt` | `47798b7b59995043d6ae3de85137ba72f1872ffb62c98aa8c5c6c5cd89425e35` |
| `run/wolf/cells/base__frontier_living_world__s45__spy.exit.json` | `run/wolf/cells/base__frontier_living_world__s45__spy.exit.json.txt` | `4ab3a5273cafd01cde09a29889cb820cdb649874fa364ff8df7764ca2d63b4c1` |
| `run/wolf/cells/base__frontier_living_world__s45__spy.json` | `run/wolf/cells/base__frontier_living_world__s45__spy.json.txt` | `2a85eac461cb7a4d6749c0dda075910221a28259c01be786eadc69ebb6b7d341` |
| `run/wolf/cells/new__frontier_living_world__s42__plain.exit.json` | `run/wolf/cells/new__frontier_living_world__s42__plain.exit.json.txt` | `187b1d3335efc3f395fde00a50945b4c299640f334a7f9957fd91c62a307109e` |
| `run/wolf/cells/new__frontier_living_world__s42__plain.json` | `run/wolf/cells/new__frontier_living_world__s42__plain.json.txt` | `92b75f6ac14d3b588f82ce15a8761b238c0a04703fced1a8492bf728312ced07` |
| `run/wolf/cells/new__frontier_living_world__s42__spy.exit.json` | `run/wolf/cells/new__frontier_living_world__s42__spy.exit.json.txt` | `b6586589db81e01ec3b009beae9a5d96a193b8636d02da84e5b16e32082e6220` |
| `run/wolf/cells/new__frontier_living_world__s42__spy.json` | `run/wolf/cells/new__frontier_living_world__s42__spy.json.txt` | `562799a308ef13744aac7d7c043cad606f1367a47a0e83cd5483b05214ebf90c` |
| `run/wolf/cells/new__frontier_living_world__s45__plain.exit.json` | `run/wolf/cells/new__frontier_living_world__s45__plain.exit.json.txt` | `54a68cfb3a4ede6c147eeef628bcab4e6ae72986f36fd1943f657a7d19f59c12` |
| `run/wolf/cells/new__frontier_living_world__s45__plain.json` | `run/wolf/cells/new__frontier_living_world__s45__plain.json.txt` | `2179104ac0347789c966fb85633ab76f5042257e5349fa325492a5171510b062` |
| `run/wolf/cells/new__frontier_living_world__s45__spy.exit.json` | `run/wolf/cells/new__frontier_living_world__s45__spy.exit.json.txt` | `1606f5f93a526ad8d8054b5dee8aa237493348ed56e21a91de66c8f7d997efcd` |
| `run/wolf/cells/new__frontier_living_world__s45__spy.json` | `run/wolf/cells/new__frontier_living_world__s45__spy.json.txt` | `01ccea9971c874d8e080844aaf71ba7f125754aa36b42df0591a9c7895e0d77a` |
| `run/wolf/cells/run_times.log` | `run/wolf/cells/run_times.log.txt` | `806ab48ead0746dc29ac19067872b6f892499167a3fa80502234348e9c496598` |
| `run/wolf/launcher.log` | `run/wolf/launcher.log.txt` | `ac84596ed4e6c050936cff2a2aff194688e06b2e0be039e0894e9b77d814af67` |
| `run/wolf/runner.json` | `run/wolf/runner.json.txt` | `5f9f92cc6f9b53e086e73bd0dcf84423ae663efbab951d0aa98304b8aa033cf9` |
| `run/wolf/subjects.json` | `run/wolf/subjects.json.txt` | `3f766ae9a813df5b554db49f0b4075709adbf5acfbdef8f6525cb120e829ccb8` |
| `run/wolf/summary/summary.json` | `run/wolf/summary/summary.json.txt` | `e7e0d20eed4c85be31b55a410c0e2167b83842798b8d26543c4db6e649ed1baf` |
| `run/wolf/watcher_base__frontier_living_world__s42__plain.log` | `run/wolf/watcher_base__frontier_living_world__s42__plain.log.txt` | `5e8e569843d2b2c32ecf492ccfd7877a50f0f62770ee89779526818dd856bd1c` |
| `run/wolf/watcher_base__frontier_living_world__s42__spy.log` | `run/wolf/watcher_base__frontier_living_world__s42__spy.log.txt` | `e62b965153f528db7e7803926c49292ab7a811ee8a3b6c9a4e0c3da9e9c25696` |
| `run/wolf/watcher_base__frontier_living_world__s45__plain.log` | `run/wolf/watcher_base__frontier_living_world__s45__plain.log.txt` | `5f863d83b06c4fb0081cf97c7570433451dc4146d2b5e51c85e660729727cfd7` |
| `run/wolf/watcher_base__frontier_living_world__s45__spy.log` | `run/wolf/watcher_base__frontier_living_world__s45__spy.log.txt` | `ef3536923904e2241c6e675e651d878aa4bfc0a552c324ce72e051582e7642e7` |
| `run/wolf/watcher_new__frontier_living_world__s42__plain.log` | `run/wolf/watcher_new__frontier_living_world__s42__plain.log.txt` | `7a6fae38b42751a23f76ae8d636a5d1b7f33b716de157e010f0c4cbc7dccaad3` |
| `run/wolf/watcher_new__frontier_living_world__s42__spy.log` | `run/wolf/watcher_new__frontier_living_world__s42__spy.log.txt` | `50f5c5886d274059ec7c5d185a310e3b380c3ba81395b0747a49dc025b79ea6e` |
| `run/wolf/watcher_new__frontier_living_world__s45__plain.log` | `run/wolf/watcher_new__frontier_living_world__s45__plain.log.txt` | `938021afe3dc047fa7deb1d54311bdf745c796c183abf3c63024dae8684d2fe0` |
| `run/wolf/watcher_new__frontier_living_world__s45__spy.log` | `run/wolf/watcher_new__frontier_living_world__s45__spy.log.txt` | `81b6d0bb22d1ffc4751a8ad7e7bb382bf1fcf338cc89ff20b8b22b54d44564e2` |
| `subjects.json` | `subjects.json.txt` | `3f766ae9a813df5b554db49f0b4075709adbf5acfbdef8f6525cb120e829ccb8` |

## Files kept under their own name

| path | sha256 |
|---|---|
| `RECORD_SET.md` | `4e0918fcbcea58bdf6ce5af314968c480023aa1011959505fb7af48610ce3044` |
| `dry_run.txt` | `1ea0c8ae6ed76d9a978925ff8d8d15add51098c32f6d4643d00893f59e253024` |
| `record.env` | `e2c765ab742dfd1ec37a50140de2472f73880360009c67b5a7bb921a5e036e90` |
| `run/kit_sha256_after_run.txt` | `697d957f465b6668cf8b3a6636317787386a10f13572d50bfefa5f34af27252b` |
| `run/wolf/SHA256SUMS` | `fd4aae34920324ccc066b2ef1f0a90dbd63ea0e9f446ec1eb4660ea370494699` |
| `run/wolf/cells/tree-data-runs/base__frontier_living_world__s42__plain/subject_trace_plain_base_frontier_living_world_42_1187643/manifest.json` | `f9272f80af6e8492a2d0c96aa0bd3c108fd0949cdfdf3fcd8a9a2c5d885b723a` |
| `run/wolf/cells/tree-data-runs/base__frontier_living_world__s42__spy/subject_trace_spy_base_frontier_living_world_42_1190200/manifest.json` | `40c69fc993b30bd25bef3d74c52feeaa36f8440da1ee2efc7cbafb467cc2f14a` |
| `run/wolf/cells/tree-data-runs/base__frontier_living_world__s45__plain/subject_trace_plain_base_frontier_living_world_45_1192747/manifest.json` | `76ca6e3bd8debc75dc9e3ba82b90edd305201c148deb93fba812a43a2267042a` |
| `run/wolf/cells/tree-data-runs/base__frontier_living_world__s45__spy/subject_trace_spy_base_frontier_living_world_45_1195772/manifest.json` | `3732f806a9c740b8249f877a2d8b7b51361d1f0ea9d30c5ba295f0ac411ab3fe` |
| `run/wolf/cells/tree-data-runs/new__frontier_living_world__s42__plain/subject_trace_plain_new_frontier_living_world_42_1175792/manifest.json` | `1299a2182d7532cb3fdd4fb40fe82baef6dc3676cfcb69b130309af19498d18c` |
| `run/wolf/cells/tree-data-runs/new__frontier_living_world__s42__spy/subject_trace_spy_new_frontier_living_world_42_1178888/manifest.json` | `7447b06dbc5f27ff1d28860a0edea1ae12e41391ba20aab9272e6240326159b9` |
| `run/wolf/cells/tree-data-runs/new__frontier_living_world__s45__plain/subject_trace_plain_new_frontier_living_world_45_1181646/manifest.json` | `bb7fad84b543482950072b71ca201cdba9fca0452700bbf3fc0f75b596974f5c` |
| `run/wolf/cells/tree-data-runs/new__frontier_living_world__s45__spy/subject_trace_spy_new_frontier_living_world_45_1184607/manifest.json` | `b39a72a21f6c5d4a34fda1c273ece2b53120c0d103ac48a64d4269bd8bbd762f` |
| `run/wolf/runner.out` | `abda964566f972eb8a184be9f3d98c34ac5e45f8cbeeb185530e8f62c530005e` |
| `run/wolf/subjects.json.sha256` | `e5dcf7f8e3f1cfcac943b4264f7d63c0df3920ff5585c1f5e4cac2d20fb72dfa` |
| `run/wolf/summary/summary.md` | `c6888c90c262982d231d09d55ce33be6f12301499be4936b4342e67dca5608b1` |
