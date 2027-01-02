extends SceneTree
## Prints where to look for pictures of one tick: the bodies outside with their people, the buildings with the
## number of bodies in them, and how many members each people has. Words: record, tick.


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	var result: RecordReader.Result = null if words.size() != 2 else RecordReader.read_file(words[0])
	if result == null or result.record == null:
		print("words: <record> <tick>")
		quit(1)
		return
	var picture: WorldPicture = PictureBuilder.new(result.record).picture(words[1].to_int())
	var members: Dictionary = {}
	var inside: Dictionary = {}
	for id: int in picture.ids():
		var fields: Dictionary = picture.fields(id)
		if PictureBuilder.is_dead(fields):
			continue
		var people: String = str(fields.get("faction_id"))
		members.get_or_add(people, []).append(fields.get("position"))
		var house: Variant = fields.get("lodged_in")
		if house != null:
			inside[house] = inside.get(house, 0) + 1
		else:
			print("body %d at %s of %s" % [id, fields.get("position"), people])
	for row: Dictionary in result.record.static_world.buildings:
		print("building %s %s at %s holds %d" % [row.get("id"), row.get("kind"), row.get("position"),
			inside.get(row.get("id"), 0)])
	for people: String in members:
		print("people %s: %d" % [people, members[people].size()])
	quit(0)
