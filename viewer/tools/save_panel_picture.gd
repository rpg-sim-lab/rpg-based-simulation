extends SceneTree
## Draws the HUD's panel with invented facts in all their states, side by side, and saves the picture.
## Words: png path.

const Invented: GDScript = preload("res://test/hud/invented_for_tests.gd")


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() != 1:
		_stop("words: <png path>")
		return
	# The window has its size only after the first frame.
	await process_frame
	# A ground like the map's, to see that the panel reads over it.
	var ground: ColorRect = ColorRect.new()
	ground.color = Color(0.35, 0.52, 0.27)
	ground.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(ground)
	var row: HBoxContainer = HBoxContainer.new()
	row.position = Vector2(12, 12)
	root.add_child(row)
	var source: PanelSource = Invented.source()
	var lists: HudLists = Invented.lists(Invented.rows())
	var crew: Array = []
	for id: int in 40:
		crew.append(Invented.zorb(100 + id))
	source.call(&"put", Invented.zorb(4), "crew_v", crew)
	source.call(&"put", Invented.zorb(4), "label_v", "A rather long invented name")
	# The long list takes the window's height, so the third stands under the first.
	for id: int in [1, 4, 2, 3]:
		var panel: ThingPanel = (load("res://hud/thing_panel.tscn") as PackedScene).instantiate()
		panel.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		row.add_child(panel)
		panel.show_thing(Invented.zorb(id), source, lists)
		if id == 3:
			row.remove_child(panel)
			panel.position = Vector2(12, 320)
			root.add_child(panel)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var picture: Image = root.get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(words[0].get_base_dir())
	var error: Error = picture.save_png(words[0])
	if error != OK:
		_stop("the picture was not saved: %s" % error_string(error))
		return
	print("saved %s, screen %s, row %s" % [words[0], root.get_visible_rect().size, row.size])
	quit(0)


func _stop(why: String) -> void:
	print(why)
	quit(1)
