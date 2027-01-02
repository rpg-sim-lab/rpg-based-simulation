extends SceneTree
## Prints the ticks with fight or death marks and where they stand, to choose a picture's tick and tile.
## Words: record.


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	var result: RecordReader.Result = null if words.size() != 1 else RecordReader.read_file(words[0])
	if result == null or result.record == null:
		print("words: <record>")
		quit(1)
		return
	var record: RunRecord = result.record
	var marks: ShownMarks = ShownMarks.new(record, 1, 1)
	for tick: int in record.mark_ticks():
		var lines: PackedStringArray = []
		for mark: Dictionary in marks.at(tick):
			lines.append("%s %d %d" % [mark["kind"], mark["tile"].x, mark["tile"].y])
		if not lines.is_empty():
			print("tick %d: %s" % [tick, ", ".join(lines)])
	quit(0)
