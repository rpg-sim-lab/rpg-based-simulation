extends SceneTree
## Prints pictures a second and the longest frame of the program with many bodies, and how long the ground takes
## to paint. Words: a record, whose world is used, and then the bodies are made up; with `own` after it, the
## record is played as it is; with `hud` after it, it is played from its middle at one zoom step with the HUD
## hidden, with a creature open and with the world open.

const BODIES: int = 150
## In a block of so many tiles across, around the middle of the world.
const ACROSS: int = 20
const TICKS: int = 2000
## A record writes all fields again this often (the simulation's setting).
const KEY_EVERY: int = 100
const SECONDS: float = 3.0


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	var hud: bool = words.size() == 2 and words[1] == "hud"
	var own: bool = hud or (words.size() == 2 and words[1] == "own")
	var header: Dictionary = _header(words[0]) if words.size() == 1 or own else {}
	if header.is_empty():
		print("words: <record> [own|hud]")
		quit(1)
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await process_frame
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = []
	root.add_child(main)
	await process_frame
	var record: RunRecord = RecordReader.read_file(words[0]).record if own else _crowd(header)
	main.show_record(record)
	_time_ground(main.view, record.static_world)
	print("screen %s, %d bodies" % [root.get_visible_rect().size, main.source.picture().ids().size()])
	var steps: Array = main.view.looks["zoom_steps"]
	if hud:
		await _measure_hud(main, int(steps[steps.size() / 2]))
		quit(0)
		return
	for step: Variant in steps:
		for run: Array in [[1, false], [16, false], [1, true]]:
			await _measure(main, int(step), run[0], run[1], own)
	quit(0)


func _measure(main: Node2D, zoom: int, speed: int, dragging: bool, own: bool) -> void:
	var camera: MapCamera = main.camera
	camera.zoom_at_middle(-99)
	while camera.zoom < zoom:
		camera.zoom_at_middle(1)
	var world: StaticWorld = main.source.record.static_world
	main.source.clock.jump(main.source.record.first_tick())
	var size: Vector2 = Vector2(world.width, world.height) * main.view.tile_pixels
	camera.center_on(
		RunParts._middle_of_bodies(main.source.picture(), size, main.view.tile_pixels) if own else size / 2.0)
	main._apply()
	main.source.clock.set_speed(speed)
	main.source.clock.play()
	await process_frame
	var start: int = Time.get_ticks_usec()
	var last: int = start
	var frames: int = 0
	var longest: int = 0
	var way: Vector2 = Vector2(-16, -6)
	while last - start < SECONDS * 1000000.0:
		if dragging:
			# There and back, a second each.
			camera.drag(way if int((last - start) / 1000000.0) % 2 == 0 else -way)
			main._apply()
		await process_frame
		var now: int = Time.get_ticks_usec()
		longest = maxi(longest, now - last)
		last = now
		frames += 1
	main.source.clock.pause()
	print("zoom %d, speed %2d%s: %.0f pictures a second, longest frame %.0f ms" % [zoom, speed,
		", dragging" if dragging else "", frames / ((last - start) / 1000000.0), longest / 1000.0])


## The HUD's cost is the time of a picture with it open less that with it hidden; `refresh` is what drawing its
## values anew takes by itself. Twice round, so that a drift of the machine shows.
func _measure_hud(main: Node2D, zoom: int) -> void:
	# "bars" is the HUD with nothing opened: the number alive and the time bar.
	for round_of: int in 2:
		for speed: int in [1, 16]:
			for shown: String in ["hidden", "bars", "creature:1", "world"]:
				main.hud.shared.close()
				if shown != "hidden" and shown != "bars":
					main.hud.shared.open(Hud.thing_of(shown))
				main.hud.get_node("Root").visible = shown != "hidden"
				main.hud.refresh()
				print("hud %s:" % shown)
				await _measure(main, zoom, speed, false, true)
				if shown == "hidden" or shown == "bars":
					continue
				var start: int = Time.get_ticks_usec()
				for turn: int in 200:
					main.source.clock.jump(main.source.record.first_tick() + 400 + turn)
				var bare: int = Time.get_ticks_usec() - start
				start = Time.get_ticks_usec()
				for turn: int in 200:
					main.source.clock.jump(main.source.record.first_tick() + 400 + turn)
					main.hud.refresh()
				print("refresh %.2f ms a tick" % ((Time.get_ticks_usec() - start - bare) / 200.0 / 1000.0))


func _time_ground(view: MapView, world: StaticWorld) -> void:
	var whole: Vector2i = Vector2i(world.width, world.height) / GroundPainter.SQUARE_TILES
	var total: int = 0
	var longest: int = 0
	for y: int in whole.y:
		for x: int in whole.x:
			var start: int = Time.get_ticks_usec()
			view.painter.paint(Vector2i(x, y))
			var spent: int = Time.get_ticks_usec() - start
			total += spent
			longest = maxi(longest, spent)
	print("ground: %d whole squares, %.1f ms a square, longest %.1f ms" % [
		whole.x * whole.y, total / 1000.0 / maxi(1, whole.x * whole.y), longest / 1000.0])


static func _header(path: String) -> Dictionary:
	var data: PackedByteArray = FileAccess.get_file_as_bytes(path)
	if path.ends_with(".gz"):
		data = data.decompress_dynamic(RecordReader.MAX_PLAIN_BYTES, FileAccess.COMPRESSION_GZIP)
	var end: int = data.find(10)
	var row: Variant = RecordReader.whole(JSON.parse_string(data.slice(0, end).get_string_from_utf8())) \
		if end > 0 else null
	return row if row is Dictionary else {}


## A record in which every body steps one tile right and back, in turn.
static func _crowd(header: Dictionary) -> RunRecord:
	var first: Dictionary = header.duplicate()
	first["seq"] = 0
	var record: RunRecord = RunRecord.new(first)
	var world: StaticWorld = record.static_world
	var corner: Vector2i = Vector2i(world.width, world.height) / 2 - Vector2i(ACROSS, BODIES / ACROSS)
	var jobs: Array[String] = ["smith", "guard", "farmer", ""]
	var species: Array[String] = ["human", "goblin", "wolf", "elf"]
	for id: int in BODIES:
		record.add_row({"type": "body", "id": id, "kind": species[id % species.size()],
			"occupation": jobs[id % jobs.size()], "seq": id + 1})
	for tick: int in TICKS:
		var bodies: Dictionary = {}
		for id: int in BODIES:
			# Every other tile, so that a step never meets a neighbour.
			var tile: Vector2i = corner + Vector2i(id % ACROSS, id / ACROSS) * 2
			bodies[str(id)] = {"position": [tile.x + tick % 2, tile.y]}
		record.add_row({"type": "key" if tick % KEY_EVERY == 0 else "tick", "t": tick, "bodies": bodies,
			"seq": BODIES + 1 + tick})
	return record
