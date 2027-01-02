extends SceneTree
## Prints how long a record takes to open, play and jump in, and the memory it uses.
## Words: the path of the record.


func _initialize() -> void:
	var path: String = _asked_path()
	var memory: int = OS.get_static_memory_usage()
	var start: int = Time.get_ticks_usec()
	var result: RecordReader.Result = RecordReader.read_file(path)
	if result.record == null:
		print("not opened: %s" % result.refusal)
		quit(1)
		return
	var record: RunRecord = result.record
	print("open: %.0f ms, memory of the record: %.0f MB" % [_since(start), _mb(OS.get_static_memory_usage() - memory)])
	var bodies: Dictionary = {}
	for tick: int in range(record.first_tick(), record.last_tick() + 1):
		bodies.merge(record.rows_at(tick))
	print("ticks %d to %d, %d bodies, %d gaps" % [record.first_tick(), record.last_tick(), bodies.size(), record.gaps().size()])
	_play(record)
	_jump(record)
	_ask(record, bodies.keys()[0])
	print("peak memory of the program: %.0f MB" % _mb(OS.get_static_memory_peak_usage()))
	quit(0)


func _play(record: RunRecord) -> void:
	var source: Source = Source.new(record)
	var start: int = Time.get_ticks_usec()
	source.clock.play()
	while source.clock.playing and source.clock.tick < source.clock.now():
		source.advance(1.0 / source.clock.ticks_per_second)
		source.picture()
	var spent: float = _since(start)
	var ticks: int = maxi(1, record.last_tick() - record.first_tick())
	print("play all ticks: %.0f ms, %.2f ms a tick" % [spent, spent / ticks])


## A fresh builder at the tick furthest from its key is the slowest jump there is.
func _jump(record: RunRecord) -> void:
	var longest: float = 0.0
	var at: int = record.first_tick()
	for tick: int in range(record.first_tick(), record.last_tick() + 1):
		if not record.is_recorded(tick) or (tick < record.last_tick() and record.is_recorded(tick + 1) and not record.is_key(tick + 1)):
			continue
		var start: int = Time.get_ticks_usec()
		PictureBuilder.new(record).picture(tick)
		var spent: float = _since(start)
		if spent > longest:
			longest = spent
			at = tick
	print("longest jump: %.1f ms (tick %d)" % [longest, at])


func _ask(record: RunRecord, body: int) -> void:
	var source: Source = Source.new(record)
	var thing: Thing = Thing.new(Thing.CREATURE, body)
	var start: int = Time.get_ticks_usec()
	source.value(thing, "timeline", record.last_tick())
	print("timeline of one body: %.0f ms" % _since(start))
	start = Time.get_ticks_usec()
	var deaths: FactValue = source.value(Thing.new(Thing.WORLD, 0), "deaths", record.last_tick())
	var count: int = (deaths.data as Array).size() if deaths.is_known() else 0
	print("all deaths: %.0f ms, %d deaths" % [_since(start), count])


func _asked_path() -> String:
	for word: String in OS.get_cmdline_user_args() + OS.get_cmdline_args():
		if word.ends_with(".jsonl") or word.ends_with(".jsonl.gz"):
			return word
	return ""


static func _since(start: int) -> float:
	return (Time.get_ticks_usec() - start) / 1000.0


static func _mb(bytes: int) -> float:
	return bytes / (1024.0 * 1024.0)
