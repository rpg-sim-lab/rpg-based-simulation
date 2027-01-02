class_name HudTelling
extends RefCounted
## How the HUD tells a thing: its name, and an event's sentence as parts in order, so that a name in it can be
## opened. Which words stand around which values is the list `events`.


## A piece of a sentence.
class Part:
	extends RefCounted
	var text: String = ""
	## What a press on it opens; null for plain words.
	var thing: Thing = null


## Between the kind and the number of a name: a space no line breaks at.
const JOIN: String = "\u00a0"

## A value of the event inside a sentence.
static var _slot: RegEx = RegEx.create_from_string("\\{([a-z_]+)\\}")


## An event is named by its sentence; anything else by the value that names its kind, else the kind and the id.
static func name_of(named: Thing, source: PanelSource, lists: HudLists) -> String:
	if named.kind == Thing.EVENT:
		var told: Array[Part] = sentence(named, source, lists)
		if not told.is_empty():
			return text_of(told)
	var kind: HudRows.Kind = lists.kinds.get(named.kind)
	if kind != null and kind.title_value != "":
		var title: FactValue = source.value(named, kind.title_value)
		if title.is_known() and title.data is ThingName:
			var made: ThingName = title.data
			return "%s%s%d" % [lists.words.text(made.kind), JOIN, made.number]
		if title.is_known() and title.data != null:
			return lists.words.text(str(title.data))
	# The only thing of its kind has no id.
	if named.id == null:
		return lists.words.text(named.kind)
	var id: String = str(int(named.id)) if named.id is float else str(named.id)
	return "%s%s%s" % [lists.words.text(named.kind), JOIN, id]


## An event as a sentence. A kind the list has no row for is told by its plain name and its bodies. Empty when
## the event is not known.
static func sentence(event: Thing, source: PanelSource, lists: HudLists) -> Array[Part]:
	var kind: FactValue = source.value(event, "event_kind")
	if not kind.is_known():
		return []
	var row: HudRows.Event = lists.events.get(str(kind.data))
	if row == null:
		return _unlisted(str(kind.data), event, source, lists)
	var text: String = lists.words.text(row.sentence)
	if row.sentence_alone != "" and not _all_there(text, event, source):
		text = lists.words.text(row.sentence_alone)
	return _filled(text, event, source, lists)


## Words with a {name} for each of `values`: a thing is named by `name_of` and can be opened, a text is its word,
## a number is written whole, and a value that is null is not recorded.
static func parts_of(text: String, values: Dictionary, name_of_thing: Callable, words: HudWords) -> Array[Part]:
	var out: Array[Part] = []
	var at: int = 0
	for slot: RegExMatch in _slot.search_all(text):
		_add(out, text.substr(at, slot.get_start() - at).strip_edges())
		var value: Variant = values.get(slot.get_string(1))
		if value == null:
			_add(out, words.text(HudWords.NOT_RECORDED))
		elif value is Thing:
			_add(out, str(name_of_thing.call(value)), value)
		else:
			_add(out, words.text(value) if value is String else str(int(value)))
		at = slot.get_end()
	_add(out, text.substr(at).strip_edges())
	return out


static func day_and_tick(at: DayTick, words: HudWords) -> String:
	return words.text("day_tick").format({"day": at.day, "tick": at.tick})


static func text_of(parts: Array[Part]) -> String:
	return "".join(parts.map(func(part: Part) -> String: return part.text))


## Every value of the sentence is there, and no name stands twice.
static func _all_there(text: String, event: Thing, source: PanelSource) -> bool:
	var things: Array[Thing] = []
	for slot: RegExMatch in _slot.search_all(text):
		var value: FactValue = source.value(event, slot.get_string(1))
		if not value.is_known() or value.data == null:
			return false
		if value.data is Thing:
			var found: Thing = value.data
			if things.any(found.equals):
				return false
			things.append(found)
	return true


static func _filled(text: String, event: Thing, source: PanelSource, lists: HudLists) -> Array[Part]:
	var out: Array[Part] = []
	var at: int = 0
	for slot: RegExMatch in _slot.search_all(text):
		_add(out, text.substr(at, slot.get_start() - at))
		var value: FactValue = source.value(event, slot.get_string(1))
		if not value.is_known():
			_add(out, lists.words.text(HudWords.NOT_RECORDED))
		elif value.data == null:
			_add(out, lists.words.text(HudWords.EMPTY))
		elif value.data is Thing:
			_add(out, name_of(value.data, source, lists), value.data)
		elif value.data is String:
			_add(out, lists.words.text(value.data))
		else:
			_add(out, str(int(value.data)))
		at = slot.get_end()
	_add(out, text.substr(at))
	return out


static func _unlisted(kind: String, event: Thing, source: PanelSource, lists: HudLists) -> Array[Part]:
	var out: Array[Part] = []
	_add(out, HudWords.plain(kind))
	var bodies: FactValue = source.value(event, "bodies")
	var between: String = ": "
	for body: Thing in bodies.data if bodies.is_known() else []:
		_add(out, between)
		_add(out, name_of(body, source, lists), body)
		between = ", "
	return out


static func _add(to: Array[Part], text: String, thing: Thing = null) -> void:
	if text.is_empty():
		return
	var part: Part = Part.new()
	part.text = text
	part.thing = thing
	to.append(part)
