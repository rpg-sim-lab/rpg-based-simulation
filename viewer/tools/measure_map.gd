extends SceneTree
## Prints pictures a second and the longest frame of the program with many bodies, and how long the ground takes
## to paint. Words: a record, whose world is used, and then the bodies are made up; with `own` after it, the
## record is played as it is; with `hud` after it, it is played from its middle at one zoom step with the HUD
## hidden, with a creature open and with the world open. In place of a record, `big <width> <height> <bodies>
## <ticks>` plays a made-up world of that size, and after the frame rates takes the longest jump and what memory
## and how many nodes there are before and after the view crosses the whole map. With `open` after that, the made-up
## world is played at the zoom steps 1, 2 and 4 only, each run twice in turns without and with a people open (one
## body in four is a member, all of them in the village), and nothing else is taken.

const BODIES: int = 150
## In a block of so many tiles across, around the middle of the world.
const ACROSS: int = 20
const TICKS: int = 2000
## A record writes all fields again this often (the simulation's setting).
const KEY_EVERY: int = 100
const SECONDS: float = 3.0
## Of the made-up big world: every this many bodies one lives in a village in the middle, so many tiles large;
## terrain changes in blocks so many tiles across; one building and one resource for so many tiles.
const VILLAGER_EVERY: int = 4
const VILLAGE: Vector2i = Vector2i(60, 40)
const BLOCK: int = 20
const TILES_A_BUILDING: int = 2000
const TILES_A_RESOURCE: int = 500
## The people of the villagers of the big world, and of the others.
const MEMBERS_OF: String = "town_council"
const OTHERS_OF: String = "goblin_warband"


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	var open: bool = words.size() == 6 and words[0] == "big" and words[5] == "open"
	var big: bool = open or (words.size() == 5 and words[0] == "big")
	var hud: bool = words.size() == 2 and words[1] == "hud"
	var own: bool = big or hud or (words.size() == 2 and words[1] == "own")
	var header: Dictionary = {} if big or not (words.size() == 1 or own) else _header(words[0])
	if header.is_empty() and not big:
		print("words: <record> [own|hud], or big <width> <height> <bodies> <ticks>")
		quit(1)
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await process_frame
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = []
	root.add_child(main)
	await process_frame
	var record: RunRecord = null
	if big:
		record = _big_world(words[1].to_int(), words[2].to_int(), words[3].to_int(), words[4].to_int())
	else:
		record = RecordReader.read_file(words[0]).record if own else _crowd(header)
	main.show_record(record)
	if not big:
		_time_ground(main.view, record.static_world)
	print("screen %s, %d bodies" % [root.get_visible_rect().size, main.source.picture().ids().size()])
	var steps: Array = main.view.looks["zoom_steps"]
	if hud:
		await _measure_hud(main, int(steps[steps.size() / 2]))
		quit(0)
		return
	if open:
		await _measure_open(main)
		quit(0)
		return
	for step: Variant in steps:
		for run: Array in [[1, false], [16, false], [1, true]]:
			await _measure(main, int(step), run[0], run[1], own)
	if big:
		await _measure_jumps(main)
		await _measure_crossing(main)
	quit(0)


## What an opened people costs.
func _measure_open(main: Node2D) -> void:
	for zoom: int in [1, 2, 4]:
		for run: Array in [[1, false], [16, false], [1, true]]:
			for turn: int in 4:
				main.hud.shared.close()
				if turn % 2 == 1:
					main.hud.shared.open(Thing.new(Thing.PEOPLE, MEMBERS_OF))
				print("%s:" % ("people open" if turn % 2 == 1 else "nothing open"))
				await _measure(main, zoom, run[0], run[1], true)
				print("    %d member lines" % main.view.objects.member_lines.lines.size())


## A jump to far ticks and back, each with the picture it makes.
func _measure_jumps(main: Node2D) -> void:
	var clock: PlayClock = main.source.clock
	var first: int = main.source.record.first_tick()
	var last: int = main.source.record.last_tick()
	var longest: int = 0
	var longest_frame: int = 0
	clock.pause()
	for turn: int in 40:
		# Steps of a prime length, so that keys and ticks far from them both come.
		var tick: int = first + (turn * 197 + 99) % (last - first + 1)
		var start: int = Time.get_ticks_usec()
		clock.jump(tick)
		longest = maxi(longest, Time.get_ticks_usec() - start)
		await process_frame
		longest_frame = maxi(longest_frame, Time.get_ticks_usec() - start)
	print("longest jump %.0f ms, with its picture %.0f ms" % [longest / 1000.0, longest_frame / 1000.0])
	# One tick on, as stepping does: the picture, what is taken of all bodies, and what is placed.
	clock.jump(first + 201)
	var start_of_steps: int = Time.get_ticks_usec()
	for turn: int in 50:
		clock.step(1)
	print("a tick on: %.1f ms" % ((Time.get_ticks_usec() - start_of_steps) / 50.0 / 1000.0))


## The view goes row by row over the whole map and back to where it was.
func _measure_crossing(main: Node2D) -> void:
	var camera: MapCamera = main.camera
	var world: StaticWorld = main.source.record.static_world
	var size: Vector2 = Vector2(world.width, world.height) * main.view.tile_pixels
	camera.center_on(size / 2.0)
	main._apply()
	await process_frame
	_print_memory("before crossing")
	for turn: int in 2:
		for row: int in 8:
			for column: int in 16:
				camera.center_on(size * Vector2(column + 0.5, row + 0.5) / Vector2(16, 8))
				main._apply()
				await process_frame
		camera.center_on(size / 2.0)
		main._apply()
		for frame: int in 30:
			await process_frame
		_print_memory("after crossing %d" % (turn + 1))


static func _print_memory(when: String) -> void:
	print("%s: %.0f MB, %d nodes" % [when, Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
		int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))])


## A world of `width` by `height` tiles with ground in blocks, buildings, resources and places, and bodies that
## all step one tile right and back.
static func _big_world(width: int, height: int, count: int, ticks: int) -> RunRecord:
	var record: RunRecord = RunRecord.new(_big_header(width, height))
	var jobs: Array[String] = ["smith", "guard", "farmer", ""]
	var species: Array[String] = ["human", "goblin", "wolf", "elf"]
	var tiles: Array[Vector2i] = []
	var village: Vector2i = (Vector2i(width, height) - VILLAGE) / 2
	var random: RandomNumberGenerator = RandomNumberGenerator.new()
	random.seed = 1
	for id: int in count:
		record.add_row({"type": "body", "id": id, "kind": species[id % species.size()],
			"occupation": jobs[id % jobs.size()], "seq": id + 1})
		if id % VILLAGER_EVERY == 0:
			tiles.append(village + Vector2i(random.randi_range(0, VILLAGE.x - 2), random.randi_range(0, VILLAGE.y - 1)))
		else:
			tiles.append(Vector2i(random.randi_range(0, width - 2), random.randi_range(0, height - 1)))
	for tick: int in ticks:
		var bodies: Dictionary = {}
		for id: int in count:
			bodies[str(id)] = {"position": [tiles[id].x + (tick + id) % 2, tiles[id].y],
				"faction_id": MEMBERS_OF if id % VILLAGER_EVERY == 0 else OTHERS_OF}
		record.add_row({"type": "key" if tick % KEY_EVERY == 0 else "tick", "t": tick, "bodies": bodies,
			"seq": count + 1 + tick})
	return record


static func _big_header(width: int, height: int) -> Dictionary:
	var names: Array = ["cave", "forest", "plain", "road", "ruin", "swamp"]
	var runs: Array = []
	for y: int in height:
		for x: int in range(0, width, BLOCK):
			runs.append_array([(x / BLOCK * 7 + y / BLOCK * 3) % names.size(), mini(BLOCK, width - x)])
	var buildings: Array = _standing(20000, ["town_hall", "shop", "blacksmith", "inn"], width, height,
		TILES_A_BUILDING, 113)
	var nodes: Array = _standing(10000, ["wood_node", "herb_patch", "iron_vein"], width, height,
		TILES_A_RESOURCE, 131)
	var places: Array = []
	for index: int in 24:
		places.append({"id": "place_%d" % index, "kind": "CAMP" if index % 2 == 0 else "RUIN",
			"position": [(index % 6) * width / 6 + width / 12, (index / 6) * height / 4 + height / 8]})
	return {"type": "header", "schema": 1, "run_id": "made-up", "seq": 0,
		"world": {"terrain": {"width": width, "height": height, "names": names, "runs": runs},
			"buildings": buildings, "nodes": nodes, "places": places}}


static func _standing(first_id: int, kinds: Array, width: int, height: int, tiles_each: int, step: int) -> Array:
	var out: Array = []
	for index: int in width * height / tiles_each:
		var tile: int = (index * tiles_each + index * step) % (width * height)
		out.append({"id": first_id + index, "kind": kinds[index % kinds.size()],
			"position": [tile % width, tile / width]})
	return out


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
