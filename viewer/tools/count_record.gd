extends SceneTree
## Holds the first page of ten creatures at three ticks against a count made straight from the file, and names
## every raw name of the record that has no word. Word: a record.

const Texts: GDScript = preload("res://tools/creature_texts.gd")


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() != 1:
		print("words: <record>")
		quit(1)
		return
	await process_frame
	var count: RefCounted = Texts.new(words[0])
	var source: Source = Source.new(RecordReader.read_file(words[0]).record)
	var lists: HudLists = HudLists.read()
	var panel: ThingPanel = (load("res://hud/thing_panel.tscn") as PackedScene).instantiate()
	root.add_child(panel)
	var wrong: int = 0
	var seen: int = 0
	for tick: int in [count.ticks / 10, count.ticks / 2, count.ticks]:
		var fields: Dictionary = count.fields_at(tick)
		source.clock.jump(tick)
		for id: int in count.ten():
			if not fields.has(id):
				print("tick %d: creature %d is not there yet" % [tick, id])
				continue
			panel.show_thing(Thing.new(Thing.CREATURE, id), PanelSource.new(source), lists)
			var expected: Array[String] = count.texts(id, tick, fields[id])
			var drawn: Array[String] = Texts.drawn(panel)
			seen += 1
			if expected != drawn:
				wrong += 1
				print("tick %d: counted %s, drawn %s" % [tick, expected, drawn])
			elif tick == count.ticks:
				print(" | ".join(drawn))
	print("%d pages compared, %d differ" % [seen, wrong])
	var missing: Dictionary = {}
	for id: int in count.bodies:
		for field: String in ["kind", "occupation"]:
			_need(missing, lists, count.bodies[id].get(field))
	for mark: Dictionary in count.deaths.values():
		_need(missing, lists, mark.get("cause"))
		_need(missing, lists, mark.get("hazard_kind"))
	for tick: int in range(0, count.ticks + 1, 20):
		for fields: Dictionary in count.fields_at(tick).values():
			if fields.get("goal") is Dictionary:
				_need(missing, lists, fields["goal"].get("project_kind"))
	print("without a word: %s" % [missing.keys()])
	quit(0 if wrong == 0 else 1)


static func _need(missing: Dictionary, lists: HudLists, raw: Variant) -> void:
	if raw is String and not lists.words.has(raw):
		missing[raw] = true
