extends GdUnitTestSuite


func test_every_script_of_the_viewer_loads() -> void:
	var broken: PackedStringArray = []
	var seen: int = _look("res://", broken)
	assert_int(seen).is_greater(0)
	assert_array(broken).is_empty()


func _look(folder: String, broken: PackedStringArray) -> int:
	var seen: int = 0
	for name: String in DirAccess.get_files_at(folder):
		if name.ends_with(".gd"):
			seen += 1
			var script: GDScript = load(folder.path_join(name)) as GDScript
			if script == null or not script.can_instantiate():
				broken.append(folder.path_join(name))
	for name: String in DirAccess.get_directories_at(folder):
		if name != "addons" and not name.begins_with("."):
			seen += _look(folder.path_join(name), broken)
	return seen
