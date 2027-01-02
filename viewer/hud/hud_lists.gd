class_name HudLists
extends RefCounted
## The six lists of the HUD, read and checked. `errors` holds a sentence per fault; what is good is used.

const FOLDER: String = "res://hud/lists"
const FILES: Array[String] = ["words", "facts", "pages", "kinds", "events", "places"]
const LEAVE_OUT: Array[String] = ["missing", "null", "both", "never"]
## The panels a row of places can put somewhere, and the parts of the screen it can name.
const PANELS: Array[String] = ["opened", "number", "time", "news"]
const PARTS: Array[String] = ["left", "right", "top", "bottom"]
## The moves the head of an opened thing can offer.
const MOVES: Array[String] = ["previous", "next", "go_to"]
const WEIGHTS: Array[String] = [Events.WEIGHT_BIG, Events.WEIGHT_NORMAL, Events.WEIGHT_SMALL]

var words: HudWords = HudWords.new()
## All by name, in the order of the file.
var kinds: Dictionary = {}
var pages: Dictionary = {}
var facts: Dictionary = {}
var events: Dictionary = {}
var places: Dictionary = {}
var errors: Array[String] = []

var _reader: ListReader = ListReader.new()
var _texts: Dictionary = {}


static func read(folder: String = FOLDER) -> HudLists:
	var texts: Dictionary = {}
	for list: String in FILES:
		var path: String = folder.path_join(list + ".json")
		if FileAccess.file_exists(path):
			texts[list] = FileAccess.get_file_as_string(path)
	return from_texts(texts)


## `texts`: list name -> the text of its file.
static func from_texts(texts: Dictionary) -> HudLists:
	var out: HudLists = HudLists.new()
	out._texts = texts
	# Each list is checked against the ones read before it.
	out._read_words()
	out._read_facts()
	out._read_pages()
	out._read_kinds()
	out._read_events()
	out._read_places()
	out.errors = out._reader.errors
	return out


func _rows(list: String, fields: Dictionary, required: Array[String]) -> Array[Dictionary]:
	if not _texts.has(list):
		_reader.errors.append("%s.json: is not there" % list)
		return []
	var all: Dictionary = {"name": ListReader.Type.TEXT}
	all.merge(fields)
	var needed: Array[String] = ["name"]
	needed.append_array(required)
	return _reader.rows(list + ".json", _texts[list], all, needed)


func _read_words() -> void:
	for row: Dictionary in _rows("words", {"text": ListReader.Type.TEXT}, ["text"]):
		words.add(row["name"], row["text"])


func _read_facts() -> void:
	var fields: Dictionary = {}
	for field: String in ["value", "form", "of", "word", "sentence", "picture", "leave_out", "word_since",
			"sentence_since", "label", "row_number", "row_change", "row_line", "row_faint"]:
		fields[field] = ListReader.Type.TEXT
	for row: Dictionary in _rows("facts", fields, ["value", "form"]):
		var fact: HudRows.Fact = HudRows.Fact.new()
		_fill(fact, row)
		if not HudForms.SCENES.has(fact.form):
			_fault(row, "form", "no form \"%s\"" % fact.form)
			continue
		if fact.form in HudForms.NEEDING_OF and fact.of == "":
			_fault(row, "of", "is not there, the form \"%s\" needs it" % fact.form)
			continue
		if not fact.leave_out in LEAVE_OUT:
			_fault(row, "leave_out", "not one of %s" % ", ".join(LEAVE_OUT))
			fact.leave_out = "never"
		for field: String in ["word", "sentence", "word_since", "sentence_since", "label"]:
			_check_word(row, field, fact.get(field))
		facts[fact.name] = fact


func _read_pages() -> void:
	var fields: Dictionary = {
		"title": ListReader.Type.TEXT, "picture": ListReader.Type.TEXT, "facts": ListReader.Type.TEXTS
	}
	for row: Dictionary in _rows("pages", fields, ["title", "facts"]):
		var page: HudRows.Page = HudRows.Page.new()
		_fill(page, row)
		_check_word(row, "title", page.title)
		page.facts = _known(row, "facts", facts, "fact")
		pages[page.name] = page


func _read_kinds() -> void:
	var fields: Dictionary = {
		"picture": ListReader.Type.TEXT, "pages": ListReader.Type.TEXTS, "title_value": ListReader.Type.TEXT,
		"moves": ListReader.Type.TEXTS
	}
	for row: Dictionary in _rows("kinds", fields, ["pages"]):
		var kind: HudRows.Kind = HudRows.Kind.new()
		_fill(kind, row)
		kind.pages = _known(row, "pages", pages, "page")
		for move: String in kind.moves.duplicate():
			if not move in MOVES:
				_fault(row, "moves", "no move \"%s\"" % move)
				kind.moves.erase(move)
		kinds[kind.name] = kind


func _read_events() -> void:
	var fields: Dictionary = {"normal_kinds": ListReader.Type.TEXTS, "on_time_bar": ListReader.Type.FLAG}
	for field: String in ["picture", "sentence", "sentence_alone", "weight", "over"]:
		fields[field] = ListReader.Type.TEXT
	for row: Dictionary in _rows("events", fields, ["sentence", "weight"]):
		var event: HudRows.Event = HudRows.Event.new()
		_fill(event, row)
		if not event.weight in WEIGHTS:
			_fault(row, "weight", "not one of %s" % ", ".join(WEIGHTS))
			continue
		_check_word(row, "sentence", event.sentence)
		_check_word(row, "sentence_alone", event.sentence_alone)
		_check_word(row, "over", event.over)
		events[event.name] = event


## The rules of the weights, as `Events.weight` takes them.
func event_rules() -> Dictionary:
	var out: Dictionary = {}
	for event: HudRows.Event in events.values():
		out[event.name] = {"weight": event.weight, "normal_kinds": event.normal_kinds}
	return out


func _read_places() -> void:
	var fields: Dictionary = {"narrow_under": ListReader.Type.NUMBER, "narrow_share": ListReader.Type.NUMBER}
	for field: String in ["wide", "narrow", "kind", "fact", "page", "sign_of", "sign_word", "sign_over"]:
		fields[field] = ListReader.Type.TEXT
	for row: Dictionary in _rows("places", fields, []):
		# The row of the window holds the limit, every other row puts a panel somewhere.
		var needed: Array = ["narrow_under"] if row["name"] == "window" else ["wide", "narrow"]
		var whole: bool = true
		for field: String in needed:
			if not row.has(field):
				_fault(row, field, "is not there")
				whole = false
		if not whole or (row["name"] != "window" and not _fits_screen(row)):
			continue
		var place: HudRows.Place = HudRows.Place.new()
		_fill(place, row)
		places[place.name] = place


func _fits_screen(row: Dictionary) -> bool:
	var out: bool = true
	if not row["name"] in PANELS:
		_fault(row, "name", "no panel \"%s\"" % row["name"])
		out = false
	for field: String in ["wide", "narrow"]:
		if not row[field] in PARTS:
			_fault(row, field, "not one of %s" % ", ".join(PARTS))
			out = false
	if row.has("kind") and not kinds.has(row["kind"]):
		_fault(row, "kind", "no kind \"%s\"" % row["kind"])
		out = false
	if row.has("fact") and not facts.has(row["fact"]):
		_fault(row, "fact", "no fact \"%s\"" % row["fact"])
		out = false
	if row.has("page") and not pages.has(row["page"]):
		_fault(row, "page", "no page \"%s\"" % row["page"])
		out = false
	for field: String in ["sign_word", "sign_over"]:
		_check_word(row, field, row.get(field, ""))
	return out


## Every field of the row into the member of the same name.
func _fill(into: RefCounted, row: Dictionary) -> void:
	for field: String in row:
		if field == ListReader.WHERE:
			continue
		if row[field] is Array:
			(into.get(field) as Array).assign(row[field])
		else:
			into.set(field, row[field])


## The names of a field that the other list has; each other one is a fault.
func _known(row: Dictionary, field: String, there: Dictionary, what: String) -> Array[String]:
	var out: Array[String] = []
	for name: String in row[field]:
		if there.has(name):
			out.append(name)
		else:
			_fault(row, field, "no %s \"%s\"" % [what, name])
	return out


func _check_word(row: Dictionary, field: String, key: String) -> void:
	if key != "" and not words.has(key):
		_fault(row, field, "no word \"%s\"" % key)


func _fault(row: Dictionary, field: String, what: String) -> void:
	_reader.errors.append("%s: field \"%s\": %s" % [row[ListReader.WHERE], field, what])
