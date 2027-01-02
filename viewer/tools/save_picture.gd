extends SceneTree
## Draws the map of one tick and saves it.
## Words: record, tick, zoom, tile x, tile y (the middle of the picture), png path.


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() != 6:
		_stop("words: <record> <tick> <zoom> <tile x> <tile y> <png path>")
		return
	var result: RecordReader.Result = RecordReader.read_file(words[0])
	if result.record == null:
		_stop("not opened: %s" % result.refusal)
		return
	var source: Source = Source.new(result.record)
	source.clock.jump(words[1].to_int())
	var view: MapView = MapView.new()
	view.setup(source, SharedState.new(source.clock))
	root.add_child(view)
	var zoom: int = maxi(1, words[2].to_int())
	view.set_zoom(zoom)
	var screen: Vector2 = Vector2(root.size)
	var middle: Vector2 = (Vector2(words[3].to_int(), words[4].to_int()) + Vector2(0.5, 0.5)) * 16.0
	view.position = (screen / 2.0 - middle * zoom).round()
	var area: Rect2 = Rect2(-view.position / zoom, screen / zoom)
	var start: int = Time.get_ticks_usec()
	var squares: int = view.show_area(area)
	var spent: float = (Time.get_ticks_usec() - start) / 1000.0
	print("painted %d squares in %.0f ms (%.0f ms a square)" % [squares, spent, spent / maxi(1, squares)])
	await process_frame
	await RenderingServer.frame_post_draw
	var error: Error = root.get_texture().get_image().save_png(words[5])
	if error != OK:
		_stop("the picture was not saved: %s" % error_string(error))
		return
	print("saved %s" % words[5])
	quit(0)


func _stop(why: String) -> void:
	print(why)
	quit(1)
