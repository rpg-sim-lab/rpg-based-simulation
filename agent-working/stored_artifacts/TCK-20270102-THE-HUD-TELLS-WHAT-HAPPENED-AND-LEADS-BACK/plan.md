---
ticket_id: TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK
artifact_type: plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-03
tags: [hud]
---

# Plan: what happened, and the way back
Result: at the right stands what happened; a click opens it, pauses and goes there; every name leads on, and back leads back.

## Step 1: the core knows the events
1. At opening every row is parsed once anyway. There a small tally notes what an event or a number over time needs: level changes per creature, who is alive, the number alive in all and per people per tick. Nothing later reads the whole record again. A growing file adds to it. What lies across a gap is not told as an event and the numbers say `not recorded` there.
2. An event is worked out, never guessed: `death`, `fight`, `level_up`, `birth`, `people_gone` (the last living member of a people dies). Each has a name for its kind, the tick it began, the tick it is known to at the asked tick, its place, who and whom, and for a fight the number of blows and who dealt how much. Its id is made of kind, tick and bodies, so that it is the same for a finished and a growing file.
3. A fight whose pair ends in a death by that fight is the death's row and no row of its own; before that death is reached it is a fight. Many blows are one fight (`Fights` has the rule).
4. Weight: a named value of the core, out of the event's default weight in the list and the kinds that count as normal there: big, normal, small. A fight or death is normal when one of the two is of a normal kind.
5. What led to it: at most three events of the last day; first those of the same two, then of the one it happened to, then of the one who did it; shown in order of time.
6. Events at a tick: those that began at or before it. The clock keeps `watched_until`, the newest tick ever shown.
7. Next and previous event of a creature or the world.

## Step 2: news, the opened event, the way
1. List `events`: a row an event kind: picture, sentence with {who} and {whom}, weight, normal kinds. Everything a panel writes comes from the lists.
2. Panel `news` at the right (below the opened thing when narrow): newest on top, three weights by theme variation, big ones taller with a sentence. Only the rows one can see exist (form `list of rows`, after the way of LazyListBox), because a run can have thousands. New rows do not move what one is reading when the list is scrolled.
3. Opened event: title is the sentence; who, whom, cause, when, blows, what led to it, previous and next. All lines are rows in the lists.
4. Opening an event in any way: remember where one was, pause, go to its tick, ask the map for its place. Opening anything else moves nothing. Back restores thing and tick, also when nothing was open before.
5. Backspace and a button do back; Escape closes as today.

## Step 3: not giving away, explaining, buildings
1. Time bar: small marks for big events and normal deaths up to `watched_until`, none after. Button `Now`: the newest tick watched; in a growing file the newest tick. The key End still goes to the end.
2. After going back, later news stays but dimmed; a click on it goes forward again.
3. Mouse-over: the word, the exact number, the full sentence, by Godot's own tooltip, its text from the lists.
4. Building: its kind as the title, who is inside as links. An opened building shows its members as today.
5. The proofs of hud_design.md section 6 that name events (3, 4, 8) and the killer to victim and back.

## Left out
World view and peoples (next ticket), filters that reach the map, messages that interrupt, reasons of a creature, names for creatures.
