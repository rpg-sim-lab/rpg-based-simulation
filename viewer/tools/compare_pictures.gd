extends SceneTree
## Compares saved pictures by pixels. Words: pairs of png paths. For each pair: how many pixels differ, and the
## rectangle they lie in.


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.is_empty() or words.size() % 2 != 0:
		print("words: <png> <png> [<png> <png> ...]")
		quit(1)
		return
	for pair: int in words.size() / 2:
		_compare(words[pair * 2], words[pair * 2 + 1])
	quit(0)


func _compare(first: String, second: String) -> void:
	var one: Image = Image.load_from_file(first)
	var two: Image = Image.load_from_file(second)
	if one == null or two == null or one.get_size() != two.get_size():
		print("%s, %s: not comparable" % [first, second])
		return
	var count: int = 0
	var where: Rect2i = Rect2i()
	for y: int in one.get_height():
		for x: int in one.get_width():
			if one.get_pixel(x, y) != two.get_pixel(x, y):
				where = Rect2i(x, y, 1, 1) if count == 0 else where.expand(Vector2i(x, y))
				count += 1
	print("%s, %s: %d pixels differ%s" % [first.get_file(), second.get_file(), count,
		"" if count == 0 else " within %s" % where])
