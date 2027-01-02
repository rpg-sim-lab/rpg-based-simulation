extends SceneTree
## Prints how long the program takes to open a record, the longest frame meanwhile, the memory, jumps and frame
## rates. Words: the path of a record, or `made` for a made-up one of about 200 MB (640x400 tiles, 800 bodies),
## written below `reports` and deleted at the end; `ask` for that file and only the time to follow one body;
## `clean` to delete a made-up file that a stopped run left behind.

const BigWorld = preload("measure_map.gd")
const MADE: String = "res://reports/long.jsonl"
const BYTES: int = 200 * 1000 * 1000
const BODIES: int = 800
const KEY_EVERY: int = 100
const ASKED_TICKS: int = 500


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() != 1:
		print("words: <record>, made, ask or clean")
		quit(1)
		return
	if words[0] == "clean":
		var there: bool = FileAccess.file_exists(MADE)
		DirAccess.remove_absolute(ProjectSettings.globalize_path(MADE))
		print("made-up file was there: %s, is there now: %s" % [there, FileAccess.file_exists(MADE)])
		quit(0)
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var made: bool = words[0] == "made" or words[0] == "ask"
	var path: String = ProjectSettings.globalize_path(MADE) if made else words[0]
	if made:
		_make(path)
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = []
	root.add_child(main)
	await process_frame
	await process_frame
	await _open(main, path)
	if main.source != null and words[0] != "ask":
		_one_row(main)
		await _jumps(main)
		await _play(main)
	elif main.source != null:
		var asked: int = Time.get_ticks_usec()
		# The whole record takes minutes: a part of it, and what that makes for all of it.
		BodyTrack.of(main.source.record, 1, ASKED_TICKS)
		var seconds: float = (Time.get_ticks_usec() - asked) / 1000000.0
		print("one body followed over %d ticks: %.1f s, so about %.0f s for all" % [
			ASKED_TICKS, seconds, seconds * (main.source.record.last_tick() + 1) / ASKED_TICKS])
	if made:
		DirAccess.remove_absolute(path)
		print("made-up file deleted: %s" % str(not FileAccess.file_exists(path)))
	quit(0)


func _open(main: Node2D, path: String) -> void:
	var before: float = _memory()
	var start: int = Time.get_ticks_usec()
	var last: int = start
	var longest: int = 0
	var frames: int = 0
	main.open(path)
	print("the call to open: %.0f ms" % ((Time.get_ticks_usec() - start) / 1000.0))
	while main.is_opening():
		await process_frame
		var now: int = Time.get_ticks_usec()
		if now - last > 100000:
			print("  a frame of %.0f ms at %.1f s" % [(now - last) / 1000.0, (now - start) / 1000000.0])
		longest = maxi(longest, now - last)
		last = now
		frames += 1
	await process_frame
	print("shown after %.1f s, %d frames meanwhile, longest frame %.0f ms" % [
		(Time.get_ticks_usec() - start) / 1000000.0, frames, longest / 1000.0])
	print("memory: %.0f MB more than before, highest point of the program %.0f MB" % [
		_memory() - before, OS.get_static_memory_peak_usage() / 1048576.0])
	if main.source != null:
		print("ticks %d to %d" % [main.source.record.first_tick(), main.source.record.last_tick()])


## What reading one row again is made of, and what showing the opened record takes.
func _one_row(main: Node2D) -> void:
	var record: RunRecord = main.source.record
	var lies: Vector3i = record._changes.get(record.first_tick() + 1)
	var line: PackedByteArray = record._pieces[lies.x].slice(lies.y, lies.y + lies.z)
	var json: JSON = JSON.new()
	var start: int = Time.get_ticks_usec()
	for turn: int in 20:
		json.parse(line.get_string_from_utf8())
	var parsed: float = (Time.get_ticks_usec() - start) / 20000.0
	start = Time.get_ticks_usec()
	for turn: int in 20:
		json.parse(line.get_string_from_utf8())
		RecordReader.bodies_of(RecordReader.whole(json.data))
	print("one row of %d bytes: parse %.1f ms, with its numbers made whole %.1f ms" % [
		lies.z, parsed, (Time.get_ticks_usec() - start) / 20000.0])
	record.revision += 1
	start = Time.get_ticks_usec()
	record.gaps()
	print("gaps %.0f ms" % ((Time.get_ticks_usec() - start) / 1000.0))


func _jumps(main: Node2D) -> void:
	var clock: PlayClock = main.source.clock
	var first: int = main.source.record.first_tick()
	var last: int = main.source.record.last_tick()
	var start: int = Time.get_ticks_usec()
	clock.jump(last)
	print("jump to the end: %.0f ms" % ((Time.get_ticks_usec() - start) / 1000.0))
	await process_frame
	var longest: int = 0
	for turn: int in 40:
		var tick: int = first + (turn * 197 + 99) % (last - first + 1)
		start = Time.get_ticks_usec()
		clock.jump(tick)
		longest = maxi(longest, Time.get_ticks_usec() - start)
		await process_frame
	print("longest of 40 jumps: %.0f ms, memory %.0f MB" % [longest / 1000.0, _memory()])


## The same stretch twice: the second time its rows are in the store.
func _play(main: Node2D) -> void:
	var clock: PlayClock = main.source.clock
	var middle: int = (main.source.record.first_tick() + main.source.record.last_tick()) / 2
	# [start, speed, HUD shown]; before a day has passed the HUD asks for no day before.
	for run: Array in [[middle, 1, true], [middle, 16, true], [middle, 16, false], [1000, 16, true], [1000, 16, false]]:
		var speed: int = run[1]
		main.hud.get_node("Root").visible = run[2]
		for again: bool in [false, true]:
			main.source.record.rows_kept = 2000 if again else 250
			if not again:
				main.source.record._parsed.clear()
			else:
				for from: int in [run[0] - KEY_EVERY, run[0] - 2500]:
					for tick: int in range(from, from + 500):
						main.source.record.rows_at(tick)
			clock.jump(run[0])
			clock.set_speed(speed)
			clock.play()
			await process_frame
			var start: int = Time.get_ticks_usec()
			var last: int = start
			var frames: int = 0
			var longest: int = 0
			while last - start < 3000000:
				await process_frame
				var now: int = Time.get_ticks_usec()
				longest = maxi(longest, now - last)
				last = now
				frames += 1
			clock.pause()
			print("from tick %d, speed %2d, HUD %s, rows %s: %.0f pictures a second, longest frame %.0f ms" % [
				run[0], speed, "shown" if run[2] else "hidden", "kept" if again else "from the bytes",frames / ((last - start) / 1000000.0), longest / 1000.0])
	print("memory after playing %.0f MB" % _memory())


static func _memory() -> float:
	return Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0


static func _make(path: String) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	file.store_line(JSON.stringify(BigWorld._big_header(640, 400)))
	var random: RandomNumberGenerator = RandomNumberGenerator.new()
	random.seed = 1
	var tiles: Array[Vector2i] = []
	var seq: int = 0
	for id: int in BODIES:
		seq += 1
		file.store_line(JSON.stringify({"type": "body", "id": id, "kind": "human", "seq": seq}))
		# Every fourth in a village in the middle of the world.
		tiles.append(Vector2i(290 + random.randi_range(0, 58), 180 + random.randi_range(0, 39)) if id % 4 == 0
			else Vector2i(random.randi_range(0, 638), random.randi_range(0, 399)))
	var tick: int = 0
	while file.get_position() < BYTES:
		var bodies: Dictionary = {}
		for id: int in BODIES:
			bodies[str(id)] = {"position": [tiles[id].x + (tick + id) % 2, tiles[id].y]}
		seq += 1
		file.store_line(JSON.stringify({"type": "key" if tick % KEY_EVERY == 0 else "tick", "t": tick,
			"bodies": bodies, "seq": seq}))
		tick += 1
	file.store_line(JSON.stringify({"type": "footer", "t": tick - 1, "seq": seq + 1}))
	print("made %.0f MB, %d ticks" % [file.get_position() / 1000000.0, tick])
	file.close()
