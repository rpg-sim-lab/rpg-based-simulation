---
status: active
layer: architecture
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering]
---

# Watch a run on your Windows computer

## Get it
1. On GitHub, signed in: **Actions**, then **Viewer** on the left, then the newest green run.
2. At the bottom, under **Artifacts**, download `viewer-windows`.

## Start it
1. Unpack the whole zip (right click, **Extract All**). Do not start it from inside the zip: it would not find its pictures and the example.
2. Double-click `viewer.exe`. It opens the example run.
3. Windows may warn about an unknown program, because it is not signed: press **More info**, then **Run anyway**.

## Use it
| Key or mouse | Does |
|---|---|
| Space | play or pause |
| Left, Right | one tick back or on |
| Minus, Equal | slower, faster |
| Home, End | first and last tick |
| Drag with the left or middle button, W A S D | move the map |
| Wheel, PageUp, PageDown | zoom |
| O | open another record |
| Press a blue name or the number alive | open it |
| Backspace | back to what was open before |
| Escape | close what is open; put away the sentence about a refused file |
| H | hide or show everything that lies over the map |

## Watch another run
1. **Actions**, then the nightly batch run you want.
2. Under **Artifacts**, download `nightly-batch-review-records-<world>` and unpack it. They are kept 14 days.
3. Drop one `.review_record.jsonl.gz` file on the viewer's window, or press O. It need not be unpacked further.

To start at a moment somebody named, open a command window in the unpacked folder:

```
viewer.exe -- --record C:\full\path\to\record.jsonl.gz --tick 600
```

## When it does not work
Tell us: the sentence on the screen (a screenshot is enough), which run `viewer-windows` came from, and the name of the record file.
