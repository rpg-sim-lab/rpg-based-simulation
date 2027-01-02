class_name MapView
extends Node2D
## The map of one source: the ground, painted in squares as it comes into view, and what stands on it.
## It is given its source and the shared state and knows no other panel. Its own pixels are the map's:
## tile (x, y) starts at (x, y) times the tile size.

## Only the speed changed the marks: the picture stayed.
signal marks_changed

const ART_FOLDER: String = "res://art/export"
const LOOKS_PATH: String = "res://data/map_looks.json"
const PREFIXES_PATH: String = "res://data/key_prefixes.json"

var source: Source = null
var shared: SharedState = null
var objects: ObjectLayer = null
var painter: GroundPainter = null
## The pictures of this view.
var library: ArtLibrary = null
var tile_pixels: int = 16
## data/map_looks.json, read once in `setup`.
var looks: Dictionary = {}
## Why there are no pictures; empty when there are.
var art_problem: String = ""
## Squares still to paint, the ones in view first.
var _waiting: Array[Vector2i] = []
## The squares in view and around it: never let go.
var _wanted: Dictionary = {}
## Paints the waiting squares while the program runs; made when first needed.
var painting: GroundPainting = null
## The fight and death marks of the shown tick (`ShownMarks`).
var marks: Array[Dictionary] = []
var mark_layer: MarkLayer = null
## Over the opened creature.
var arrow: OpenedArrow = OpenedArrow.new()
var _shown_marks: ShownMarks = null
## How often the things near the view were taken anew: by another tick, record or part of the map.
var placed: int = 0
## How a people looks.
var peoples: PeoplesLooks = PeoplesLooks.read()
## The thing under the mouse, or null.
var hovered: Thing = null
## Where the opened thing and the one under the mouse are at the shown tick.
var _opened: OpenedPlaces = OpenedPlaces.new()
var _hovered: OpenedPlaces = OpenedPlaces.new()
## Building id -> its entry in `_standing`.
var _buildings: Dictionary = {}
## Vector2i tile -> the entry of the body there, of those near the view.
var _bodies_at: Dictionary = {}
## The speed the marks were asked for.
var _mark_speed: int = 0
## What stands before the name of an event in the keys of the art, and the pictures asked for so far.
var _event_prefix: String = ""
var _event_pictures: Dictionary = {}
var _art_folder: String = ""
var _rules: GroundRules = null
var _area: Rect2 = Rect2()

var _places: BodyPlaces = null
var _body_looks: BodyLooks = null
## Everything that stands, as `ObjectPlaces` worked it out, and where in the list what lies near a square is.
var _standing: Array = []
var _standing_cells: CellTable = null
## The squares near the view; empty before the view was told what is on the screen: then nothing is left out.
var _near: Rect2i = Rect2i()
## The picture and record revision the bodies were taken from; between two ticks only their places move.
var _taken: WorldPicture = null
var _taken_revision: int = -1
## The part of the tick the bodies were last placed with.
var _drawn_part: float = 1.0
var _ground: Node2D = null
var _squares: Dictionary = {}
var _square_pixels: int = 0


func setup(of: Source, state: SharedState, art_folder: String = ART_FOLDER) -> void:
	source = of
	shared = state
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	looks = _json(LOOKS_PATH)
	var rules: GroundRules = GroundRules.read(art_folder.path_join("ground_rules.json"))
	_art_folder = art_folder
	_rules = rules
	library = ArtLibrary.new(art_folder, rules)
	var stand_in: StandIn = StandIn.new()
	var world: StaticWorld = source.record.static_world
	tile_pixels = rules.tile_pixels
	art_problem = library.problem
	painter = GroundPainter.new(world, library, rules, stand_in)
	_square_pixels = GroundPainter.SQUARE_TILES * rules.tile_pixels
	_ground = Node2D.new()
	add_child(_ground)
	objects = ObjectLayer.new()
	objects.looks = looks
	objects.tile_pixels = rules.tile_pixels
	var prefixes: Dictionary = _json(PREFIXES_PATH)
	_event_prefix = prefixes["event"]
	_standing = ObjectPlaces.new(library, stand_in, looks, prefixes, rules.tile_pixels).of(world)
	_standing_cells = CellTable.new(rules.tile_pixels)
	for index: int in _standing.size():
		_standing_cells.add(Vector2(_standing[index]["foot"]), index)
		if _standing[index].get("family") == "building":
			_buildings[_standing[index]["id"]] = _standing[index]
	objects.entries = _standing
	objects.gap_at = Vector2(world.width, world.height) * rules.tile_pixels / 2.0
	add_child(objects)
	objects.opened.outline = peoples.outline
	objects.opened.line_pixels = float(looks["opened_line_pixels"])
	objects.opened.edge_pixels = float(looks["opened_edge_pixels"])
	mark_layer = MarkLayer.new()
	mark_layer.screen_scale = float(looks["mark_screen_scale"])
	for kind: String in [ShownMarks.FIGHT, ShownMarks.DEATH]:
		mark_layer.textures[kind] = ImageTexture.create_from_image(_mark_picture(kind, prefixes, stand_in))
	add_child(mark_layer)
	mark_layer.lie_among(objects.sorted)
	arrow.outline = peoples.outline
	arrow.size_pixels = float(looks["opened_arrow_pixels"])
	arrow.edge_pixels = float(looks["opened_edge_pixels"])
	add_child(arrow)
	_shown_marks = ShownMarks.new(source.record, int(looks["fight_mark_ticks"]), int(looks["death_mark_ticks"]))
	_places =BodyPlaces.new(source.record, rules.tile_pixels)
	_body_looks = BodyLooks.new(library, looks, prefixes, rules.tile_pixels)
	_body_looks.peoples = peoples
	shared.filter_changed.connect(_on_filter_changed)
	source.picture_changed.connect(refresh)
	shared.opened_changed.connect(_on_opened_changed)
	refresh()


## The picture of a kind of event: that of its mark on the map, else that of the art, else null.
func event_picture(name: String) -> Texture2D:
	if mark_layer.textures.has(name):
		return mark_layer.textures[name]
	if not _event_pictures.has(name):
		var key: String = library.key_for(_event_prefix, name)
		var image: Image = null if key.is_empty() else library.picture(key)
		_event_pictures[name] = null if image == null else ImageTexture.create_from_image(image)
	return _event_pictures[name]


func set_zoom(step: int) -> void:
	scale = Vector2(step, step)
	objects.zoom = step
	# What a body looks like depends on the zoom.
	_taken = null
	refresh()


## Places the bodies of the shown tick; `part` below 0 takes it from the clock. While the picture stays, they
## only move.
func refresh(part: float = -1.0) -> void:
	_drawn_part = _clock_part() if part < 0.0 else part
	var picture: WorldPicture = source.picture()
	if picture != _taken or source.record.revision != _taken_revision:
		_taken = picture
		_taken_revision = source.record.revision
		# Asked of every body: read from the picture itself. `Source.value` answers for one that is not in it.
		var earlier: WorldPicture = source.picture_before()
		var before: Callable = func(id: int, name: String) -> FactValue:
			if earlier.has_body(id):
				return FactValue.known(earlier.fields(id).get(name))
			return source.value(Thing.new(Thing.CREATURE, id), name, picture.tick - 1)
		_places.take(picture, before)
		_body_looks.coloured = shared.filter(SharedState.PEOPLES, false)
		objects.house_dots = _house_dots()
		objects.inside = _places.inside
		objects.gap_line = _gap_line(picture)
		_take_marks()
		_take_opened()
		_place()
	else:
		objects.move(_way())
		_show_opened()


## What of the map lies at a screen pixel and can be opened, or null.
func thing_at(screen: Vector2) -> Thing:
	return MapPick.at((screen - position) / scale.x, float(looks["click_pixels"]) / scale.x, objects.bodies,
		objects.entries)


## The thing under the mouse gets the outline of an opened one, more weakly.
func hover(thing: Thing) -> void:
	if (thing == null and hovered == null) or (thing != null and thing.equals(hovered)):
		return
	hovered = thing
	_take_opened()
	_show_opened()


func _on_filter_changed(name: String) -> void:
	if name == SharedState.PEOPLES:
		# The bodies look different.
		_taken = null
		refresh()


## Building id -> the dot of the people most numerous in it; none while the peoples are not told apart.
func _house_dots() -> Dictionary:
	var out: Dictionary = {}
	if _body_looks.coloured:
		for house: Variant in _places.house_peoples:
			out[house] = peoples.dot(_places.house_peoples[house])
	return out


func _on_opened_changed() -> void:
	_take_opened()
	_show_opened()


func _take_opened() -> void:
	var picture: WorldPicture = source.picture()
	var shown: Thing = shared.shown()
	var place: FactValue = null
	if shown != null and shown.kind == Thing.EVENT:
		place = source.value(shown, "place", picture.tick)
	_opened = OpenedPlaces.of(shown, picture, source.record, _buildings, place)
	# The mouse finds no event.
	var under: Thing = null if hovered == null or hovered.equals(shown) else hovered
	_hovered = OpenedPlaces.of(under, picture, source.record, _buildings)
	# Only an opened thing is a people: the mouse finds none.
	objects.show_members(_opened.member_tiles, _opened.member_buildings, peoples.color_of(_opened.people))


func _show_opened() -> void:
	var zoom: int = objects.zoom
	var far: bool = _body_looks.step_of(zoom) == "far"
	var made: Array[Dictionary] = []
	for pair: Array in [[_hovered, float(looks["hover_strength"])], [_opened, 1.0]]:
		made.append_array(OpenedLayer.shapes_of(pair[0], pair[1], _bodies_at, _buildings, tile_pixels, far, zoom))
	objects.opened.show_shapes(made, zoom)
	_show_arrow(zoom)


## Above the head of the opened creature outside and above the mark on its tile; not for one in a building, and
## never for the one under the mouse.
func _show_arrow(zoom: int) -> void:
	if _opened.tile == null or not _opened.at_feet:
		arrow.hide()
		return
	var at: Vector2i = _opened.tile
	var foot: Vector2 = Vector2(at.x + 0.5, at.y + 1) * tile_pixels
	var top: float = foot.y - (tile_pixels if _body_looks.step_of(zoom) == "far" else float(looks["figure_pixels"]))
	if _bodies_at.has(at):
		var entry: Dictionary = _bodies_at[at]
		foot = entry["foot"]
		top = BodyLooks.top_of(entry, float(looks["label_pixels"]) / zoom) + foot.y - (entry["end"] as Vector2).y
	top = minf(top, mark_layer.top_of(at))
	arrow.point_at(Vector2(foot.x, top - float(looks["mark_gap_pixels"]) / zoom), zoom)


func _take_marks() -> void:
	var clock: PlayClock = source.clock
	_mark_speed = clock.speed
	marks = _shown_marks.at(source.picture().tick, ShownMarks.least_ticks(float(looks["mark_least_seconds"]),
		clock.ticks_per_second, clock.speed))


func _show_marks() -> void:
	var zoom: int = objects.zoom
	var heads: Variant = null
	if _body_looks.step_of(zoom) != "far":
		heads = {}
		for entry: Dictionary in objects.bodies:
			heads[entry["tile"]] = BodyLooks.top_of(entry, float(looks["label_pixels"]) / zoom)
	mark_layer.show_marks(marks, tile_pixels, zoom, heads, float(looks["figure_pixels"]),
		float(looks["mark_gap_pixels"]))


func _mark_picture(kind: String, prefixes: Dictionary, stand_in: StandIn) -> Image:
	var key: String = library.key_for(prefixes["event"], kind)
	var image: Image = null if key.is_empty() else library.picture(key)
	if image != null:
		return image
	library.report_missing("event %s" % kind)
	return stand_in.picture("event_%s" % kind)


## Puts into the layer what is near the view; with no view told yet, everything.
func _place() -> void:
	var near: Rect2i = _near if _near.has_area() else Rect2i(-1, -1,
		source.record.static_world.width / CellTable.TILES + 3, source.record.static_world.height / CellTable.TILES + 3)
	objects.bodies = _body_looks.entries(_places.within(near, 1.0), objects.zoom, _places.taken)
	objects.move(_way())
	placed += 1
	_bodies_at = {}
	for entry: Dictionary in objects.bodies:
		_bodies_at[entry["tile"]] = entry
	_show_marks()
	_show_opened()


## How much of the way from the tick before is shown.
func _way() -> float:
	return clampf(_drawn_part, 0.0, 1.0) if looks["smoothing"] else 1.0


## The squares near the view changed: other things stand in the layer.
func _come_near(near: Rect2i) -> void:
	if near == _near:
		return
	_near = near
	objects.entries = _standing_cells.within(near).map(func(index: int) -> Dictionary: return _standing[index])
	_place()


func _process(_delta: float) -> void:
	if source != null:
		if _clock_part() != _drawn_part:
			refresh()
		if source.clock.speed != _mark_speed:
			_take_marks()
			_show_marks()
			_show_opened()
			marks_changed.emit()
	paint_along()


func _notification(what: int) -> void:
	# A task must be waited for; what it painted of a closed world is not used.
	if what == NOTIFICATION_PREDELETE and painting != null:
		painting.drop()


## Paused, every body is on its recorded tile.
func _clock_part() -> float:
	return source.clock.part() if source.clock.playing else 1.0


func _gap_line(picture: WorldPicture) -> String:
	if not picture.is_gap:
		return ""
	for gap: Vector2i in source.record.gaps():
		if picture.tick >= gap.x and picture.tick <= gap.y:
			return RunRecord.gap_line(gap)
	return ""


## Paints at once all of `area` (map pixels) and around it that is not painted yet; returns how many squares
## that were.
func show_area(area: Rect2) -> int:
	look_at_area(area)
	var painted: int = 0
	while paint_next():
		painted += 1
	return painted


## Notes what is on the screen now; the missing squares are painted beside the frames.
func look_at_area(area: Rect2) -> void:
	if area == _area:
		return
	_area = area
	_come_near(_standing_cells.cells_of(area, float(looks["view_margin_pixels"])))
	var world: StaticWorld = source.record.static_world
	var around: Array[Vector2i] = []
	_waiting = []
	_wanted = {}
	for square: Vector2i in squares_for(area, Vector2i(world.width, world.height), _square_pixels):
		_wanted[square] = true
		if _squares.has(square):
			continue
		if _in_view(square):
			_waiting.append(square)
		else:
			around.append(square)
	_waiting.append_array(around)


## For the start: what is on the screen, at once.
func paint_view(area: Rect2) -> void:
	look_at_area(area)
	while not _waiting.is_empty() and _in_view(_waiting[0]):
		paint_next()


## Paints one waiting square at once; false when none waits.
func paint_next() -> bool:
	if _waiting.is_empty():
		return false
	var square: Vector2i = _waiting[0]
	_show_square(square, painter.paint(square))
	return true


## One step of a running program: takes over a square painted beside the frames and starts the next one. Ground
## that is not there yet stays empty.
func paint_along() -> void:
	if painting != null and painting.done():
		var image: Image = painting.take()
		if not _squares.has(painting.square):
			_show_square(painting.square, image)
	if _waiting.is_empty():
		return
	if painting == null:
		var own: ArtLibrary = ArtLibrary.new(_art_folder, _rules)
		own.missing = library.missing.duplicate()
		painting = GroundPainting.new(GroundPainter.new(source.record.static_world, own, _rules, StandIn.new()))
	if not painting.busy():
		painting.start(_waiting[0])


func _show_square(square: Vector2i, image: Image) -> void:
	_waiting.erase(square)
	var sprite: Sprite2D = Sprite2D.new()
	sprite.centered = false
	sprite.position = Vector2(square * _square_pixels)
	sprite.texture = ImageTexture.create_from_image(image)
	_ground.add_child(sprite)
	_squares[square] = sprite
	_let_go()


## Above the number kept, the squares furthest from the middle of the view go first; none in or around the view.
func _let_go() -> void:
	var over: int = _squares.size() - int(looks["ground_squares_kept"])
	if over <= 0:
		return
	var middle: Vector2 = _area.get_center() / _square_pixels - Vector2(0.5, 0.5)
	var far: Array = _squares.keys().filter(func(square: Vector2i) -> bool: return not _wanted.has(square))
	far.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		return middle.distance_squared_to(a) > middle.distance_squared_to(b))
	for square: Vector2i in far.slice(0, over):
		(_squares[square] as Sprite2D).queue_free()
		_squares.erase(square)


func painted_squares() -> Array:
	return _squares.keys()


## The picture shown for a painted square.
func picture_of(square: Vector2i) -> Image:
	return (_squares[square] as Sprite2D).texture.get_image()


## The squares that are on the screen and not painted yet.
func missing_in_view() -> Array[Vector2i]:
	return _waiting.filter(_in_view)


func _in_view(square: Vector2i) -> bool:
	return _area.intersects(Rect2(Vector2(square * _square_pixels), Vector2(_square_pixels, _square_pixels)))


## The squares in view and one around them, inside a world of `world_tiles`.
static func squares_for(area: Rect2, world_tiles: Vector2i, square_pixels: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var last_of_world: Vector2i = Vector2i((Vector2(world_tiles) / GroundPainter.SQUARE_TILES).ceil()) - Vector2i.ONE
	var first: Vector2i = Vector2i((area.position / square_pixels).floor()) - Vector2i.ONE
	var last: Vector2i = Vector2i((area.end / square_pixels).ceil())
	for y: int in range(maxi(first.y, 0), mini(last.y, last_of_world.y) + 1):
		for x: int in range(maxi(first.x, 0), mini(last.x, last_of_world.x) + 1):
			out.append(Vector2i(x, y))
	return out


static func _json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))
