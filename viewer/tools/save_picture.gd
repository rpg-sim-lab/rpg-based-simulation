extends SceneTree
## Draws the map of one tick and saves it.
## Words: record, tick, zoom, tile x, tile y (the middle of the picture), png path, and if wanted, in any order:
## the part of the tick (0 to 1: how far the bodies are on their way from the tick before; without it they are
## there), the size of the window as <width>x<height>, things to open in the HUD one after the other
## (`creature:9`, `world`, `event:death/2/4`), `back=<tick>` to go to an earlier tick afterwards, `peoples` to turn
## the peoples switch on, `page=<name>` for the page the things are opened on, `over=<x>,<y>` to rest the mouse on that point of the window until its tooltip shows, and
## `grey` to save the picture without colour.
## The HUD is drawn when a size or a thing is given. An opened event takes the map to its place.

## Ticks from the asked one on that are placed to time what one tick costs.
const TIMED_TICKS: int = 100


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() < 6 or words.size() > 14:
		_stop("words: <record> <tick> <zoom> <tile x> <tile y> <png path> [<part>] [<width>x<height>] [<thing>...] "
			+ "[back=<tick>] [peoples] [page=<name>] [over=<x>,<y>] [grey]")
		return
	var part: float = 1.0
	var window: Vector2i = Vector2i.ZERO
	var opened: PackedStringArray = []
	var back: int = -1
	var peoples: bool = false
	var grey: bool = false
	var page: String = ""
	var over: Vector2 = Vector2.INF
	for word: String in words.slice(6):
		if word == "peoples":
			peoples = true
		elif word == "grey":
			grey = true
		elif word.begins_with("page="):
			page = word.trim_prefix("page=")
		elif word.begins_with("over="):
			var at: PackedStringArray = word.trim_prefix("over=").split(",")
			over = Vector2(at[0].to_float(), at[1].to_float())
		elif word.is_valid_float():
			part = word.to_float()
		elif word.split("x").size() == 2 and word.split("x")[0].is_valid_int():
			window = Vector2i(word.split("x")[0].to_int(), word.split("x")[1].to_int())
		elif word.begins_with("back="):
			back = word.trim_prefix("back=").to_int()
		else:
			opened.append(word)
	var result: RecordReader.Result = RecordReader.read_file(words[0])
	if result.record == null:
		_stop("not opened: %s" % result.refusal)
		return
	# The window has its size only after the first frame.
	await process_frame
	if window != Vector2i.ZERO:
		root.size = window
		await process_frame
	var source: Source = Source.new(result.record)
	var tick: int = words[1].to_int()
	source.clock.jump(tick)
	var view: MapView = MapView.new()
	view.setup(source, SharedState.new(source.clock))
	view.set_process(false)
	root.add_child(view)
	view.shared.set_filter(SharedState.PEOPLES, peoples)
	var zoom: int = maxi(1, words[2].to_int())
	view.set_zoom(zoom)
	_time_ticks(view, source, source.clock.tick)
	view.refresh(part)
	var screen: Vector2 = root.get_visible_rect().size
	var free: Vector2 = screen / 2.0
	var free_area: Rect2 = Rect2(Vector2.ZERO, screen)
	var edges: EdgeMarks = EdgeMarks.new()
	edges.setup(view)
	root.add_child(edges)
	var tile: Array = [Vector2i(words[3].to_int(), words[4].to_int())]
	if window != Vector2i.ZERO or not opened.is_empty():
		var hud: Hud = Hud.make(source, view.shared)
		hud.set_pictures(view.event_picture)
		edges.told = hud.mark_text
		view.shared.go_to_asked.connect(func(asked: Vector2i) -> void: tile[0] = asked)
		root.add_child(hud)
		for thing: String in opened:
			hud.open_page(Hud.thing_of(thing), page)
		if back >= 0:
			source.clock.jump(back)
		view.refresh(part)
		# The rows of the news are placed once the containers have their sizes.
		for frame: int in 3:
			hud.refresh()
			await process_frame
		free_area = hud.free_area()
		free = free_area.get_center()
		for event: WorldEvent in source.events.at(source.clock.watched_until):
			if Events.weight(source.record, event, source.event_rules) == Events.WEIGHT_BIG:
				print("large in the news: %s" % event.id)
	var middle: Vector2 = (Vector2(tile[0]) + Vector2(0.5, 0.5)) * 16.0
	view.position = (free - middle * zoom).round()
	edges.show_marks(free_area)
	print("%d marks at this tick, %d at the edge" % [view.marks.size(), edges.shown().size()])
	var area: Rect2 = Rect2(-view.position / zoom, screen / zoom)
	var start: int = Time.get_ticks_usec()
	var squares: int = view.show_area(area)
	var spent: float = (Time.get_ticks_usec() - start) / 1000.0
	print("painted %d squares in %.0f ms (%.0f ms a square)" % [squares, spent, spent / maxi(1, squares)])
	await process_frame
	if over != Vector2.INF:
		var motion: InputEventMouseMotion = InputEventMouseMotion.new()
		motion.position = over
		motion.global_position = over
		root.push_input(motion)
		# Longer than Godot waits before it shows a tooltip.
		await create_timer(1.5).timeout
	await RenderingServer.frame_post_draw
	var picture: Image = root.get_texture().get_image()
	print("screen %s, picture %s, the asked tile is at %s" % [screen, picture.get_size(), view.position + middle * zoom])
	if grey:
		picture.convert(Image.FORMAT_L8)
	DirAccess.make_dir_recursive_absolute(words[5].get_base_dir())
	var error: Error = picture.save_png(words[5])
	if error != OK:
		_stop("the picture was not saved: %s" % error_string(error))
		return
	print("saved %s" % words[5])
	quit(0)


## Places the bodies of the ticks from `tick` on, one after the other, as playing does.
func _time_ticks(view: MapView, source: Source, tick: int) -> void:
	view.refresh(1.0)
	var count: int = mini(TIMED_TICKS, source.clock.now() - tick)
	var start: int = Time.get_ticks_usec()
	for at: int in range(tick + 1, tick + count + 1):
		source.clock.jump(at)
	var spent: float = (Time.get_ticks_usec() - start) / 1000.0
	print("placing the bodies: %.2f ms a tick over %d ticks, with the tick before" % [spent / maxi(1, count), count])
	source.clock.jump(tick)


func _stop(why: String) -> void:
	print(why)
	quit(1)
