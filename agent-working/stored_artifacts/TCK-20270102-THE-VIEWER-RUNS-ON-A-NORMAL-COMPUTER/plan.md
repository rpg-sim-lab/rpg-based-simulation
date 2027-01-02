---
ticket_id: TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER
artifact_type: plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map]
---

# Plan: the viewer runs on a normal computer
Result: a zip from GitHub. Unpack, double-click, see a run; drop another record on the window.

## Step 1: opening (worker, GDScript)
1. `main.gd` opens a record in three ways, all through the same `open()`: the command line, a file choice, a file dropped on the window. A second record replaces the first completely (view, source, camera, tail); nothing of the first is left.
2. Start without a record: the sentence on the screen and one button "Open a record". The choice is the system's own file window where there is one. A key in the shared list opens it at any time.
3. A dropped or chosen file that is refused: the sentence says why; what was shown before stays.
4. `--tick <n>` beside `--record`: jumps there, paused. Outside the recorded ticks: the nearest end, as the clock does.
5. `--check` beside `--record`: for the build. Opens, draws one frame, prints one line (ticks, bodies, number of pictures loaded, pictures missing) and ends with 0; a refused record or no pictures at all ends with 1.
6. Where the pictures are: `res://art/export` when it is there, else the folder `art` beside the program. One place decides this.
7. Started with no words, a file named `example.review_record.jsonl.gz` beside the program is opened by itself.

## Step 2: the build (worker, workflow and page)
1. `viewer/export_presets.cfg`: Windows x86_64, release, one program file with its data inside; without tests, add-on and tools; with the JSON files. Nothing secret is in it.
2. `.github/workflows/viewer.yml`: a second job, after the tests, on Linux: engine and templates with checked sums, art by `get_art.py`, export, newest nightly record of `frontier_living_world` as the example (when none can be had: the fixture, and the job says so), a short text file, upload as `viewer-windows`, kept 30 days.
3. A third job on a Windows runner takes that upload, unpacks it and runs `--check` on the example: the program must end with 0. It may also try one picture with the software renderer; that part never fails the job.
4. `docs/viewer/viewer_on_windows.md`: one page for the owner in plain words: get it, start it, the Windows warning, keys, other records.
5. `tests/tools/test_viewer_workflow.py` grows with it: sums checked before unpacking, every action pinned, no write permission, the Windows check after the build.

## Left out
Linux and Mac builds, installers, signing, updates, a menu, a list of recent files.
