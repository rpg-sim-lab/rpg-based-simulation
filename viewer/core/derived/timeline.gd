class_name Timeline
extends RefCounted
## One body's timeline and heading, line for line as the web page and the text reader write them.
## A line is {tick, text}.


## The lines as known at `until`: later moments are cut before folding, so no line carries a later value.
static func lines(record: RunRecord, moments: Array[Moment], until: int) -> Array[Dictionary]:
	var left: Array[Moment] = moments.filter(func(m: Moment) -> bool: return m.tick <= until)
	var out: Array[Dictionary] = []
	for gap: Vector2i in record.gaps():
		if gap.x > until:
			break
		_fold(left.filter(func(m: Moment) -> bool: return m.tick < gap.x), out)
		left = left.filter(func(m: Moment) -> bool: return m.tick >= gap.x)
		out.append({"tick": gap.x, "text": RunRecord.gap_line(gap)})
	_fold(left, out)
	return out


## The body's name, its people and the level it was first recorded with.
static func heading(record: RunRecord, id: int) -> String:
	var first: Dictionary = {}
	for tick: int in range(record.first_tick(), record.last_tick() + 1):
		if record.rows_at(tick).has(id):
			first = record.rows_at(tick)[id]
			break
	var people: String = RecordNames.people(record, first.get("faction_id"))
	var level: Variant = first.get("level")
	return "%s, %s, level %s" % [RecordNames.body(record, id),
		"people unknown" if people.is_empty() else people,
		RecordNames.UNKNOWN if level == null else str(level)]


static func _fold(moments: Array[Moment], out: Array[Dictionary]) -> void:
	var run: Array[Moment] = []
	for moment: Moment in moments:
		if not run.is_empty() and (moment.kind.is_empty() or moment.kind != run[-1].kind or moment.late):
			out.append(_line(run))
			run = []
		run.append(moment)
	if not run.is_empty():
		out.append(_line(run))


static func _line(run: Array[Moment]) -> Dictionary:
	var first: Moment = run[0]
	var last: Moment = run[-1]
	var at: String = ("by t%d" if first.late else "t%d") % first.tick
	var text: String = "%s %s" % [at, first.text]
	if run.size() > 1 and first.kind == "gold":
		text = "%s-t%d gold %s -> %s (%d changes)" % [
			at, last.tick, first.text.split(" ")[1], last.text.split(" ")[-1], run.size()]
	elif run.size() > 1:
		text = "%s-t%d %s (after %d other target(s))" % [at, last.tick, last.text, run.size() - 1]
	return {"tick": first.tick, "text": text}
