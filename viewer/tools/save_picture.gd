extends SceneTree
## Draws the map of one tick and saves it.
## Words: record, tick, zoom, tile x, tile y (the middle of the picture), png path, and if wanted the part of
## the tick (0 to 1: how far the bodies are on their way from the tick before; without it they are there).

## Ticks from the asked one on that are placed to time what one tick costs.
const TIMED_TICKS: int = 100


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() != 6 and words.size() != 7:
		_stop("words: <record> <tick> <zoom> <tile x> <tile y> <png path> [<part of the tick>]")
		return
	var result: RecordReader.Result = RecordReader.read_file(words[0])
	if result.record == null:
		_stop("not opened: %s" % result.refusal)
		return
	# The window has its size only after the first frame.
	await process_frame
	var source: Source = Source.new(result.record)
	var tick: int = words[1].to_int()
	source.clock.jump(tick)
	var view: MapView = MapView.new()
	view.setup(source, SharedState.new(source.clock))
	view.set_process(false)
	root.add_child(view)
	var zoom: int = maxi(1, words[2].to_int())
	view.set_zoom(zoom)
	_time_ticks(view, source, source.clock.tick)
	view.refresh(words[6].to_float() if words.size() == 7 else 1.0)
	var screen: Vector2 = root.get_visible_rect().size
	var middle: Vector2 = (Vector2(words[3].to_int(), words[4].to_int()) + Vector2(0.5, 0.5)) * 16.0
	view.position = (screen / 2.0 - middle * zoom).round()
	var area: Rect2 = Rect2(-view.position / zoom, screen / zoom)
	var start: int = Time.get_ticks_usec()
	var squares: int = view.show_area(area)
	var spent: float = (Time.get_ticks_usec() - start) / 1000.0
	print("painted %d squares in %.0f ms (%.0f ms a square)" % [squares, spent, spent / maxi(1, squares)])
	await process_frame
	await RenderingServer.frame_post_draw
	var picture: Image = root.get_texture().get_image()
	print("screen %s, picture %s, the asked tile is at %s" % [screen, picture.get_size(), view.position + middle * zoom])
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
