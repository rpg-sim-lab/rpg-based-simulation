class_name ObjectLayer
extends Node2D
## Shows what is near the view: places under all, then what marks the opened thing (`opened`), then buildings,
## resources and bodies together from back to front (Godot's y sorting), then names and numbers. Each is a `ThingNode` of a pool that only grows to the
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
## Building id -> the dot shown beside its number; taken over with the next `inside`.
var house_dots: Dictionary = {}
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
## A tile, in map pixels.
var tile_pixels: int = 16
var zoom: int = 1:
	set(value):
		zoom = value
		_show_things()
		_show_bodies()
		_show_gap()

## On the ground: over the places and their names, under every figure and building.
var opened: OpenedLayer = OpenedLayer.new()

## The lines of the members of the opened people, under every figure as well.
var member_lines: MemberLine = MemberLine.new()

## The tiles and building ids with members of the opened people, and its colour; set by `show_members`.
var _member_tiles: Dictionary = {}
var _member_buildings: Dictionary = {}
var _member_color: Color = Color.WHITE
var _under: Array = []
var _standing: Array = []
var _textures: Dictionary = {}
var _places_pool: Node2D = Node2D.new()
var _standing_pool: Node2D = Node2D.new()
var _body_pool: Node2D = Node2D.new()
## Buildings, resources and bodies under one y sorting.
var sorted: Node2D = Node2D.new()
var _gap: MapText = null
## The bodies in the order of their nodes: by id, so that on one foot line Godot draws them in that order.
var _by_id: Array = []
var _plate_settings: LabelSettings = null
var _name_settings: LabelSettings = null
var _plate_box: StyleBoxFlat = StyleBoxFlat.new()
var _no_box: StyleBoxEmpty = StyleBoxEmpty.new()


func _init() -> void:
	add_child(_places_pool)
	add_child(opened)
	add_child(member_lines)
	# One sorted whole of two lists: on one foot line the later one, the bodies, is in front.
	sorted.y_sort_enabled = true
	add_child(sorted)
	for pool: Node2D in [_standing_pool, _body_pool]:
		pool.y_sort_enabled = true
		sorted.add_child(pool)


## Moves the bodies to `part` of the way from the tick before, 1 for the recorded tile. Nothing else changes.
func move(part: float) -> void:
	var moved: bool = false
	for index: int in _by_id.size():
		var entry: Dictionary = _by_id[index]
		if entry["from"] != entry["end"]:
			entry["foot"] = (entry["from"] as Vector2).lerp(entry["end"], part)
			_stand(_body_pool.get_child(index), entry["foot"])
			moved = true
	if moved and not _member_tiles.is_empty():
		_place_lines()


## A thin line at the feet of each body and building named, and of no other. The line's edge, width and dark
## colour are those of `opened`.
func show_members(tiles: Dictionary, buildings: Dictionary, color: Color) -> void:
	if tiles == _member_tiles and buildings == _member_buildings and color == _member_color:
		return
	_member_tiles = tiles
	_member_buildings = buildings
	_member_color = color
	_place_lines()


## Puts the lines where their bodies and buildings now stand.
func _place_lines() -> void:
	var out: Array[Rect2] = []
	if not _member_buildings.is_empty():
		for index: int in mini(_standing.size(), _standing_pool.get_child_count()):
			var entry: Dictionary = _standing[index]
			if entry.get("family") == "building" and _member_buildings.has(entry["id"]):
				out.append(_line_under(_standing_pool.get_child(index), entry, 0.0))
	if not _member_tiles.is_empty():
		for index: int in _by_id.size():
			var entry: Dictionary = _by_id[index]
			if _member_tiles.has(entry["tile"]):
				out.append(_line_under(_body_pool.get_child(index), entry, 0.8 * tile_pixels))
	member_lines.show_lines(out, _member_color, opened.outline, opened.edge_pixels / float(zoom))


## Under the picture of `entry`, `wide` map pixels long, for 0 as long as most of the picture.
func _line_under(node: ThingNode, entry: Dictionary, wide: float) -> Rect2:
	var sprite: Dictionary = entry["sprites"][0]
	var size: Vector2 = (sprite["image"] as Image).get_size()
	var at: Vector2 = Vector2(sprite["at"]) - Vector2(entry.get("end", entry["foot"]))
	var pixel: float = 1.0 / zoom
	var long: float = wide if wide > 0.0 else 0.8 * size.x
	var tall: float = opened.line_pixels * pixel
	# Under the figure or under the dot.
	var center: Vector2 = node.position + Vector2(at.x + size.x / 2.0, at.y + size.y + 2.0 * pixel)
	return Rect2(center - Vector2(long, tall) / 2.0, Vector2(long, tall))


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
	_place_lines()


func _show_bodies() -> void:
	if looks.is_empty():
		return
	_by_id = bodies.duplicate()
	_by_id.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["id"] < b["id"])
	_fill(_body_pool, _by_id)
	for index: int in _by_id.size():
		(_body_pool.get_child(index) as ThingNode).show_count(_by_id[index], 0, self)
	_place_lines()


func _show_counts() -> void:
	# Places come before buildings and resources and show no number.
	for index: int in mini(_standing.size(), _standing_pool.get_child_count()):
		var entry: Dictionary = _standing[index]
		var number: int = inside.get(entry["id"], 0) if entry.get("family") == "building" else 0
		var node: ThingNode = _standing_pool.get_child(index)
		node.show_count(entry, number, self)
		node.show_house_dot(house_dots.get(entry["id"]) if number > 0 else null, number,
			BodyLooks.dot_factor(looks, zoom), self)


func _show_gap() -> void:
	if gap_line.is_empty():
		if _gap != null:
			_gap.hide()
		return
	if _gap == null:
		_gap = MapText.new(ThingNode.COUNT_ABOVE + 1)
		add_child(_gap)
	write_plate(_gap, gap_at, gap_line)
