class_name Moments
extends RefCounted
## All moments of one body, in order: from its marks, its fights and the changes of its fields.

## The quiet ticks that end a fight on the web page, whose timeline is written line for line here.
const WEB_PAGE_QUIET_TICKS: int = 3


static func of(record: RunRecord, id: int) -> Array[Moment]:
	var out: Array[Moment] = _of_marks(record, id)
	out.append_array(_of_fights(record, id))
	var before: Variant = null
	var seen: int = 0
	for entry: Array in BodyTrack.of(record, id, record.last_tick()):
		var tick: int = entry[0]
		var fields: Dictionary = entry[1]
		if before == null:
			if not out.any(func(found: Moment) -> bool: return found.tick == tick and found.order == 0):
				out.append(Moment.new(tick, 0, "first recorded at %s, goal %s" % [
					RecordNames.place(record, fields.get("position")), Changes.goal_text(record, fields.get("goal"))]))
		else:
			out.append_array(Changes.between(record, tick, before, fields, tick != seen + 1))
		before = fields
		seen = tick
	for index: int in out.size():
		out[index].index = index
	out.sort_custom(_earlier)
	return out


static func _earlier(one: Moment, two: Moment) -> bool:
	if one.tick != two.tick:
		return one.tick < two.tick
	return one.index < two.index if one.order == two.order else one.order < two.order


static func _of_marks(record: RunRecord, id: int) -> Array[Moment]:
	var out: Array[Moment] = []
	for tick: int in record.mark_ticks():
		for mark: Dictionary in record.marks_at(tick):
			if mark.get("body") != id:
				continue
			match str(mark.get("kind")):
				"arrival":
					out.append(Moment.new(tick, 0, _arrival(record, mark.get("how"))))
				"death":
					out.append(Moment.new(tick, 9, _death(record, mark)))
				"gone":
					out.append(Moment.new(tick, 9, "is gone, with no death record"))
	return out


static func _arrival(record: RunRecord, how: Variant) -> String:
	var source: String = str(how.get("kind", RecordNames.UNKNOWN)) if how is Dictionary else RecordNames.UNKNOWN
	if source != "BIRTH":
		return "joins the world (%s)" % source
	var parents: PackedStringArray = []
	for parent: Variant in how.get("parents", []):
		parents.append(RecordNames.body(record, parent))
	return "born to %s" % ", ".join(parents)


static func _death(record: RunRecord, mark: Dictionary) -> String:
	var killer: Variant = mark.get("killer")
	var by: String = "" if killer == null else ", by %s" % RecordNames.body(record, killer)
	var hazard: Variant = mark.get("hazard_kind")
	var from: String = "" if hazard == null or str(hazard).is_empty() else ", %s" % str(hazard)
	var cause: Variant = mark.get("cause")
	return "dies (%s%s%s)" % [RecordNames.UNKNOWN if cause == null else str(cause), from, by]


static func _of_fights(record: RunRecord, id: int) -> Array[Moment]:
	var out: Array[Moment] = []
	for fight: Fight in Fights.of(record, record.last_tick(), WEB_PAGE_QUIET_TICKS):
		if not id in fight.pair:
			continue
		var other: int = fight.other(id)
		var name: String = RecordNames.body(record, other)
		var tally: String = "%d hit(s), %s dealt, %s taken" % [
			fight.hits, str(fight.dealt_by(id)), str(fight.dealt_by(other))]
		if fight.first == fight.last and not fight.cut_by_gap:
			out.append(Moment.new(fight.first, 7, "fights %s: %s" % [name, tally]))
			continue
		var end: String = "unknown after tick %d" % fight.last if fight.cut_by_gap else "ends"
		out.append(Moment.new(fight.first, 7, "fights %s" % name))
		out.append(Moment.new(fight.last, 8, "fight with %s %s: %s" % [name, end, tally]))
	return out
