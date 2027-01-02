class_name Changes
extends RefCounted
## What changed: in one body from one recorded tick to the next, and in the numbers alive over a day.
## The wording is the web page's (frontend/src/lib/reviewRecord/timeline.ts).

const ARRIVES: int = 2 # order within a tick; never read across a gap
const UNKNOWN: String = RecordNames.UNKNOWN


static func between(record: RunRecord, tick: int, before: Dictionary, after: Dictionary, late: bool) -> Array[Moment]:
	var out: Array[Moment] = []
	var add: Callable = func(order: int, text: String, kind: String = "") -> void:
		out.append(Moment.new(tick, order, text, kind, late))
	if _differs(before, after, "target") and after.get("target") != null:
		add.call(1, "heads to %s" % RecordNames.place(record, after["target"]), "target")
	var position: Variant = after.get("position")
	if not late and position != null and not _same(position, before.get("position")) \
			and (_same(position, before.get("target")) or _same(position, after.get("target"))):
		add.call(ARRIVES, "arrives at %s" % RecordNames.place(record, position))
	if _differs(before, after, "lodged_in"):
		if after.get("lodged_in") != null:
			add.call(3, "lodges at %s" % RecordNames.building(record, after["lodged_in"]))
		elif before.get("lodged_in") != null:
			add.call(3, "leaves %s" % RecordNames.building(record, before["lodged_in"]))
		else:
			add.call(3, "leaves its lodging")
	if _differs(before, after, "movement_mode"):
		add.call(4, "mode %s" % _word(after, "movement_mode"))
	if _differs(before, after, "goal"):
		add.call(5, "goal %s" % goal_text(record, after.get("goal")))
	if _differs(before, after, "faction_id"):
		add.call(6, "people %s -> %s" % [_people(record, before), _people(record, after)])
	if _differs(before, after, "level"):
		add.call(6, "level %s -> %s" % [_word(before, "level"), _word(after, "level")])
	if _differs(before, after, "gold"):
		add.call(6, "gold %s -> %s" % [_word(before, "gold"), _word(after, "gold")], "gold")
	return out


static func goal_text(record: RunRecord, goal: Variant) -> String:
	if not goal is Dictionary:
		return "none"
	var text: String = "%s/%s" % [_or(goal.get("project_kind"), "none"), _or(goal.get("objective_kind"), "none")]
	var target: Variant = goal.get("target_body")
	return text if target == null else "%s on %s" % [text, RecordNames.body(record, target)]


## Alive in a picture, of one people or of all when `people` is empty. Not recorded in a gap, and for a
## people when no body of the tick carries one.
static func alive(picture: WorldPicture, people: String = "") -> FactValue:
	if picture.is_gap:
		return FactValue.not_recorded()
	var count: int = 0
	var named: bool = false
	for fields: Dictionary in picture.bodies().values():
		named = named or fields.has("faction_id")
		var of_it: bool = people.is_empty() or str(fields.get("faction_id")) == people
		if of_it and not PictureBuilder.is_dead(fields):
			count += 1
	return FactValue.known(count) if named or people.is_empty() else FactValue.not_recorded()


## `now` less `then`; not recorded when either end is not.
static func difference(now: FactValue, then: FactValue) -> FactValue:
	if now.is_known() and then.is_known():
		return FactValue.known(now.data - then.data)
	return FactValue.not_recorded()


static func _differs(before: Dictionary, after: Dictionary, name: String) -> bool:
	return not _same(before.get(name, UNKNOWN), after.get(name, UNKNOWN))


static func _same(one: Variant, two: Variant) -> bool:
	return typeof(one) == typeof(two) and one == two


static func _or(value: Variant, unset: String) -> String:
	return unset if value == null else str(value)


static func _word(fields: Dictionary, name: String) -> String:
	return _or(fields.get(name), UNKNOWN)


static func _people(record: RunRecord, fields: Dictionary) -> String:
	var name: String = RecordNames.people(record, fields.get("faction_id"))
	return "unknown" if name.is_empty() else name
