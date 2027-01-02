class_name ObjectLayer
extends Node2D
## Shows what is near the view: places under all, then buildings, resources and bodies together from back to
## front (Godot's y sorting), then names and numbers. Each is a `ThingNode` of a pool that only grows to the
## most that were near at once. Text keeps its size on the screen at every zoom.

## What `ObjectPlaces` worked out, of it what is near the view.
var entries: Array = []:
	set(value):
		entries = value
		_under = value.filter(func(entry: Dictionary) -> bool: return entry["under"])
		_standing = value.filter(func(entry: Dictionary) -> bool: return not entry["under"])
		_show_things()
## What `BodyLooks` worked out for the bodies near the view, from back to front.
var bodies: Array = []:
	set(value):
		bodies = value
		_show_bodies()
## Building id -> number of bodies in it.
var inside: Dictionary = {}:
	set(value):
		inside = value
		_show_counts()
## Shown in `gap_at` when not empty.
var gap_line: String = "":
	set(value):
		gap_line = value
		_show_gap()
var gap_at: Vector2 = Vector2.ZERO
var looks: Dictionary = {}:
	set(value):
		looks = value
		_make_styles()
var zoom: int = 1:
	set(value):
		zoom = value
		_show_things()
		_show_bodies()
		_show_gap()

var _under: Array = []
var _standing: Array = []
var _textures: Dictionary = {}
var _places_pool: Node2D = Node2D.new()
var _standing_pool: Node2D = Node2D.new()
var _body_pool: Node2D = Node2D.new()
var _gap: MapText = null
## The bodies in the order of their nodes: by id, so that on one foot line Godot draws them in that order.
var _by_id: Array = []
var _plate_settings: LabelSettings = null
var _name_settings: LabelSettings = null
var _plate_box: StyleBoxFlat = StyleBoxFlat.new()
var _no_box: StyleBoxEmpty = StyleBoxEmpty.new()


func _init() -> void:
	add_child(_places_pool)
	# One sorted whole of two lists: on one foot line the later one, the bodies, is in front.
	var sorted: Node2D = Node2D.new()
	sorted.y_sort_enabled = true
	add_child(sorted)
	for pool: Node2D in [_standing_pool, _body_pool]:
		pool.y_sort_enabled = true
		sorted.add_child(pool)


## Moves the bodies to `part` of the way from the tick before, 1 for the recorded tile. Nothing else changes.
func move(part: float) -> void:
	for index: int in _by_id.size():
		var entry: Dictionary = _by_id[index]
		if entry["from"] != entry["end"]:
			entry["foot"] = (entry["from"] as Vector2).lerp(entry["end"], part)
			_stand(_body_pool.get_child(index), entry["foot"])


## The shown nodes from back to front as Godot draws them: the places, then by foot line and, on one line, as
## they stand in the tree.
func drawn() -> Array:
	var out: Array = _shown(_places_pool)
	var sorted: Array = _shown(_standing_pool) + _shown(_body_pool)
	var order: Array = range(sorted.size())
	order.sort_custom(func(a: int, b: int) -> bool:
		var one: float = sorted[a].position.y
		var two: float = sorted[b].position.y
		return one < two or (one == two and a < b))
	return out + order.map(func(index: int) -> ThingNode: return sorted[index])


static func _shown(pool: Node2D) -> Array:
	return pool.get_children().filter(func(node: Node) -> bool: return (node as ThingNode).visible)


func texture(image: Image) -> ImageTexture:
	if not _textures.has(image):
		_textures[image] = ImageTexture.create_from_image(image)
	return _textures[image]


func write_plate(text: MapText, at: Vector2, line: String) -> void:
	text.write(at, line, zoom, _plate_settings, _plate_box)


func write_name(text: MapText, line: String) -> void:
	text.write(Vector2(0.0, float(looks["label_pixels"]) / zoom), line, zoom, _name_settings, _no_box)


func _make_styles() -> void:
	_plate_settings = LabelSettings.new()
	_plate_settings.font = ThemeDB.fallback_font
	_plate_settings.font_size = int(looks["label_pixels"])
	_plate_settings.font_color = Color.html(looks["label_color"])
	_name_settings = _plate_settings.duplicate()
	_name_settings.outline_size = int(looks["label_outline_pixels"])
	_name_settings.outline_color = Color.html(looks["label_outline_color"])
	_plate_box.bg_color = Color.html(looks["plate_color"])
	_plate_box.content_margin_left = 2.0
	_plate_box.content_margin_right = 2.0


## On a whole screen pixel, also between two tiles.
func _stand(node: ThingNode, foot: Vector2) -> void:
	node.position = (foot * zoom).round() / zoom


## The first nodes of `pool` show these entries, the rest of it is hidden.
func _fill(pool: Node2D, list: Array) -> void:
	for index: int in list.size():
		if index == pool.get_child_count():
			pool.add_child(ThingNode.new())
		var node: ThingNode = pool.get_child(index)
		node.show_entry(list[index], self)
		_stand(node, Vector2(list[index]["foot"]))
		node.show()
	for index: int in range(list.size(), pool.get_child_count()):
		(pool.get_child(index) as ThingNode).hide()


func _show_things() -> void:
	if looks.is_empty():
		return
	_fill(_places_pool, _under)
	_fill(_standing_pool, _standing)
	_show_counts()


func _show_bodies() -> void:
	if looks.is_empty():
		return
	_by_id = bodies.duplicate()
	_by_id.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["id"] < b["id"])
	_fill(_body_pool, _by_id)
	for index: int in _by_id.size():
		(_body_pool.get_child(index) as ThingNode).show_count(_by_id[index], 0, self)


func _show_counts() -> void:
	# Places come before buildings and resources and show no number.
	for index: int in mini(_standing.size(), _standing_pool.get_child_count()):
		var entry: Dictionary = _standing[index]
		var number: int = inside.get(entry["id"], 0) if entry.get("family") == "building" else 0
		(_standing_pool.get_child(index) as ThingNode).show_count(entry, number, self)


func _show_gap() -> void:
	if gap_line.is_empty():
		if _gap != null:
			_gap.hide()
		return
	if _gap == null:
		_gap = MapText.new(ThingNode.COUNT_ABOVE + 1)
		add_child(_gap)
	write_plate(_gap, gap_at, gap_line)
