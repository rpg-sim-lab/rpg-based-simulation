extends SceneTree
## Draws the map of one tick and saves it.
## Words: record, tick, zoom, tile x, tile y (the middle of the picture), png path, and if wanted, in any order:
## the part of the tick (0 to 1: how far the bodies are on their way from the tick before; without it they are
## there), the size of the window as <width>x<height>, a thing to open in the HUD (`creature:9`, `world`),
## `peoples` to turn the peoples switch on and `grey` to save the picture without colour.
## The HUD is drawn when a size or a thing is given.

## Ticks from the asked one on that are placed to time what one tick costs.
const TIMED_TICKS: int = 100


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() < 6 or words.size() > 11:
		_stop("words: <record> <tick> <zoom> <tile x> <tile y> <png path> [<part>] [<width>x<height>] [<thing>] "
			+ "[peoples] [grey]")
		return
	var part: float = 1.0
	var window: Vector2i = Vector2i.ZERO
	var opened: String = ""
	var peoples: bool = false
	var grey: bool = false
	for word: String in words.slice(6):
		if word == "peoples":
			peoples = true
		elif word == "grey":
			grey = true
		elif word.is_valid_float():
			part = word.to_float()
		elif word.split("x").size() == 2 and word.split("x")[0].is_valid_int():
			window = Vector2i(word.split("x")[0].to_int(), word.split("x")[1].to_int())
		else:
			opened = word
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
	if window != Vector2i.ZERO or not opened.is_empty():
		var hud: Hud = Hud.make(source, view.shared)
		root.add_child(hud)
		if not opened.is_empty():
			view.shared.open(Hud.thing_of(opened))
			hud.refresh()
		hud.sort_now()
		free_area = hud.free_area()
		free = free_area.get_center()
	var middle: Vector2 = (Vector2(words[3].to_int(), words[4].to_int()) + Vector2(0.5, 0.5)) * 16.0
	view.position = (free - middle * zoom).round()
	edges.show_marks(free_area)
	print("%d marks at this tick, %d at the edge" % [view.marks.size(), edges.shown().size()])
	var area: Rect2 = Rect2(-view.position / zoom, screen / zoom)
	var start: int = Time.get_ticks_usec()
	var squares: int = view.show_area(area)
	var spent: float = (Time.get_ticks_usec() - start) / 1000.0
	print("painted %d squares in %.0f ms (%.0f ms a square)" % [squares, spent, spent / maxi(1, squares)])
	await process_frame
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
