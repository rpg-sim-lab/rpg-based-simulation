extends SceneTree
## Plays a stretch of a record in the program itself and quits, for the engine's movie option:
## godot --path viewer --write-movie /full/path/film.avi --fixed-fps 20 -s res://tools/play_film.gd -- <words>
## The seconds are those of the film: the frame deltas added up, not the clock on the wall.

const USAGE: String = "words: <record> <tick> <zoom> <tile x> <tile y> <speed> <seconds> [<thing to open>]"


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() < 7 or words.size() > 8 or not int(words[5]) in PlayClock.SPEEDS or float(words[6]) <= 0.0:
		_fail(USAGE)
		return
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = PackedStringArray(["--record", words[0]])
	root.add_child(main)
	await process_frame
	if main.source == null:
		_fail(main.notice)
		return
	var camera: MapCamera = main.camera
	var steps: Array = main.view.looks["zoom_steps"]
	var zoom: int = int(words[2])
	if not steps.any(func(step: Variant) -> bool: return int(step) == zoom):
		_fail("zoom is one of %s" % str(steps))
		return
	main.source.clock.jump(int(words[1]))
	if words.size() == 8:
		main.hud.shared.open(Hud.thing_of(words[7]))
	camera.zoom_at_middle(-steps.size())
	while camera.zoom < zoom:
		camera.zoom_at_middle(1)
	camera.center_on((Vector2(float(words[3]), float(words[4])) + Vector2(0.5, 0.5)) * main.view.tile_pixels)
	main._apply()
	main.view.paint_view(camera.area())
	main.source.clock.set_speed(int(words[5]))
	main.source.clock.play()
	var played: float = 0.0
	while played < float(words[6]):
		await process_frame
		played += root.get_process_delta_time()
	print("played %.1f seconds, to tick %d" % [played, main.source.clock.tick])
	quit(0)


func _fail(sentence: String) -> void:
	print(sentence)
	quit(1)
