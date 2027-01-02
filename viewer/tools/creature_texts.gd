extends RefCounted
## What the first page of a creature must read, counted straight from the file's rows: nothing of the core or of
## the HUD is used. For a record without losses.

var ticks: int = 0
## id -> the body row
var bodies: Dictionary = {}
## id -> the death mark
var deaths: Dictionary = {}
var peoples: Dictionary = {}

var _rows: Array = []
var _words: Dictionary = {}
var _day: int = 2400


func _init(path: String) -> void:
	var data: PackedByteArray = FileAccess.get_file_as_bytes(path)
	if path.ends_with(".gz"):
		data = data.decompress_dynamic(1 << 30, FileAccess.COMPRESSION_GZIP)
	for line: String in data.get_string_from_utf8().split("\n", false):
		var row: Dictionary = JSON.parse_string(line)
		_rows.append(row)
		match row["type"]:
			"header":
				peoples = row.get("peoples", {})
				_day = int(row.get("ticks_per_day", _day))
			"body":
				bodies[int(row["id"])] = row
			"mark":
				if row["kind"] == "death":
					deaths[int(row["body"])] = row
			"key", "tick":
				ticks = maxi(ticks, int(row["t"]))
	for word: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://hud/lists/words.json")):
		_words[word["name"]] = word["text"]


## id -> the fields of every body at `tick`; a dead one keeps those of its death tick.
func fields_at(tick: int) -> Dictionary:
	var out: Dictionary = {}
	var dead: Dictionary = {}
	for row: Dictionary in _rows:
		if not row["type"] in ["key", "tick"] or int(row["t"]) > tick:
			continue
		for text: String in row["bodies"]:
			var id: int = text.to_int()
			if dead.has(id):
				continue
			var fields: Dictionary = out.get(id, {})
			fields.merge(row["bodies"][text], true)
			out[id] = fields
			if fields.get("alive") == false:
				dead[id] = true
	return out


## Ten creatures to look at: some that die, some that want something of another, then any.
func ten() -> Array[int]:
	var out: Array[int] = []
	for id: int in deaths:
		if out.size() < 4:
			out.append(id)
	for row: Dictionary in _rows:
		for text: String in row.get("bodies", {}):
			var goal: Variant = row["bodies"][text].get("goal")
			if out.size() < 7 and goal is Dictionary and goal.get("target_body") != null \
					and not text.to_int() in out:
				out.append(text.to_int())
	var others: Array = bodies.keys()
	others.sort()
	for id: int in others:
		if out.size() < 10 and not id in out:
			out.append(id)
	return out


## The title and the lines "word: value" of one creature at `tick`, with its fields from `fields_at`.
func texts(id: int, tick: int, fields: Dictionary) -> Array[String]:
	var out: Array[String] = [_name(id)]
	var occupation: Variant = bodies[id].get("occupation")
	out.append("Role: %s" % ("none" if occupation == null else _word(occupation)))
	var people: String = "not recorded"
	if fields.has("faction_id"):
		var faction: Variant = fields["faction_id"]
		people = "none" if faction == null else str(peoples.get(faction, faction))
	out.append("People: %s" % people)
	var death: Variant = deaths.get(id)
	if death != null and int(death["t"]) <= tick:
		var hazard: Variant = death.get("hazard_kind")
		out.append("Died of: %s" % _word(death["cause"] if hazard == null else hazard))
		if death.get("killer") != null:
			out.append("Killed by: %s" % _name(int(death["killer"])))
		out.append("Died on: Day %d, tick %d" % [int(death["t"]) / _day + 1, int(death["t"])])
	else:
		var goal: Variant = fields.get("goal")
		if not fields.has("goal"):
			out.append("Wants: not recorded")
			out.append("Towards: not recorded")
		elif goal != null:
			out.append("Wants: %s" % _word(goal["project_kind"]))
			if goal.get("target_body") != null:
				out.append("Towards: %s" % _name(int(goal["target_body"])))
	var max_hp: Variant = fields.get("max_hp", bodies[id].get("max_hp"))
	out.append("Health: %s / %s" % [_amount(fields.get("hp")), _amount(max_hp)])
	out.append("Level: %s" % _amount(fields.get("level")))
	out.append("Gold: %s" % _amount(fields.get("gold")))
	return out


func _name(id: int) -> String:
	return "%s %d" % [_word(bodies[id]["kind"]), id]


func _word(raw: Variant) -> String:
	return _words.get(raw, str(raw))


static func _amount(value: Variant) -> String:
	return "not recorded" if value == null else str(int(value))


## The same texts as one can read them on a drawn panel.
static func drawn(panel: ThingPanel) -> Array[String]:
	var out: Array[String] = [_spaced((panel.get_node("Body/Title") as Label).text)]
	for form: Node in panel.get_node("Body/Facts").get_children():
		if not (form as Control).visible:
			continue
		var value: Node = form.get_node("Status")
		if not (value as Control).visible:
			value = form.get_node("Shown")
			if value.has_node("Amount"):
				value = value.get_node("Amount")
		out.append("%s: %s" % [(form.get_node("Word") as Label).text, _spaced(value.get("text"))])
	return out


## A name on the panel holds a space that does not break; a count from the file has a plain one.
static func _spaced(text: String) -> String:
	return text.replace(HudTelling.JOIN, " ")
