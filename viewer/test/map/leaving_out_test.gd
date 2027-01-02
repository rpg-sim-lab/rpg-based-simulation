extends GdUnitTestSuite
## What is shown for a view is what would be shown without leaving anything out: the full lists cut to what
## reaches into the view, in the same order.

const Rows = preload("../core/record_rows_for_tests.gd")
const SHARED: String = "frontier_living_world_42.jsonl"


func _view(record: RunRecord) -> MapView:
	var source: Source = Source.new(record)
	var view: MapView = auto_free(MapView.new())
	view.setup(source, SharedState.new(source.clock), create_temp_dir("no_art"))
	add_child(view)
	view.set_process(false)
	return view


## One line for each shown node, back to front: what it is, where it stands, its pictures and texts.
static func _told(view: MapView) -> Array:
	return view.objects.drawn().map(_line)


static func _line(node: ThingNode) -> String:
	var parts: PackedStringArray = [str(node.thing_id), str(node.position)]
	for child: Node in node.get_children():
		if child is Sprite2D and (child as Sprite2D).visible:
			parts.append("%s %s" % [(child as Sprite2D).position, (child as Sprite2D).texture.get_rid().get_id()])
		elif child is MapText and (child as MapText).visible:
			parts.append("%s %s" % [(child as MapText).position, (child as MapText).text()])
	return " | ".join(parts)


## What a node covers on the map, its texts counted generously.
static func _covers(node: ThingNode) -> Rect2:
	var out: Rect2 = Rect2(node.position, Vector2.ZERO)
	for child: Node in node.get_children():
		if child is Sprite2D and (child as Sprite2D).visible:
			var sprite: Sprite2D = child
			out = out.merge(Rect2(node.position + sprite.position, sprite.texture.get_size()))
		elif child is MapText and (child as MapText).visible:
			var text: MapText = child
			var half: float = text.text().length() * 4.0
			out = out.merge(Rect2(node.position + text.position - Vector2(half, 12), Vector2(half * 2.0, 24)))
	return out


func test_what_reaches_into_the_view_from_any_edge_is_shown_at_each_zoom() -> void:
	var view: MapView = _view(RecordReader.read_file(Rows.fixture_path(SHARED)).record)
	var wrong: Array = []
	for zoom: Variant in view.looks["zoom_steps"]:
		view.look_at_area(Rect2(-10000, -10000, 20000, 20000))
		view.set_zoom(int(zoom))
		var nodes: Array = view.objects.drawn()
		var all: Array = nodes.map(_line)
		var covers: Array = nodes.map(_covers)
		assert_int(all.size()).is_greater(20)
		var size: Vector2 = Vector2(320, 180) / int(zoom)
		# A view that a thing reaches into by one pixel from the left, the right, above and below.
		for index: int in range(0, covers.size(), 3):
			var of: Rect2 = covers[index]
			var middle: Vector2 = of.get_center() - size / 2.0
			for corner: Vector2 in [Vector2(of.position.x - size.x + 1.0, middle.y), Vector2(of.end.x - 1.0, middle.y),
					Vector2(middle.x, of.position.y - size.y + 1.0), Vector2(middle.x, of.end.y - 1.0)]:
				var area: Rect2 = Rect2(corner, size)
				view.look_at_area(area)
				var shown: Array = _told(view)
				var at: int = 0
				for line: String in all:
					if at < shown.size() and shown[at] == line:
						at += 1
				if at != shown.size():
					wrong.append("zoom %d, %s: not in the order of all: %s" % [zoom, area, shown[at]])
				for other: int in all.size():
					if area.intersects(covers[other]) and not shown.has(all[other]):
						wrong.append("zoom %d, %s: left out %s" % [zoom, area, all[other]])
	assert_array(wrong.slice(0, 5)).is_empty()


## Every picture must be smaller than the margin that is kept around the view.
func test_no_picture_is_wider_than_the_margin() -> void:
	var view: MapView = _view(RecordReader.read_file(Rows.fixture_path(SHARED)).record)
	var margin: float = view.looks["view_margin_pixels"]
	view.set_zoom(3)
	for node: ThingNode in view.objects.drawn():
		var covered: Rect2 = _covers(node)
		assert_float((covered.position - node.position).abs().x).is_less(margin)
		assert_float((covered.position - node.position).abs().y).is_less(margin)
		assert_float((covered.end - node.position).abs().x).is_less(margin)


func test_after_the_view_crossed_the_whole_map_the_number_of_nodes_is_level() -> void:
	var view: MapView = _view(RecordReader.read_file(Rows.fixture_path(SHARED)).record)
	var world: StaticWorld = view.source.record.static_world
	var size: Vector2 = Vector2(world.width, world.height) * view.tile_pixels
	var counts: Array = []
	for turn: int in 3:
		for row: int in 6:
			for column: int in 8:
				view.look_at_area(Rect2(size * Vector2(column, row) / Vector2(8, 6), Vector2(320, 180)))
		view.look_at_area(Rect2(size / 2.0, Vector2(320, 180)))
		counts.append(view.objects.find_children("*", "", true, false).size())
	assert_int(counts[1]).is_equal(counts[0])
	assert_int(counts[2]).is_equal(counts[0])


func test_moving_between_two_ticks_moves_only_the_places_of_the_bodies() -> void:
	var view: MapView = _view(Rows.record([
		Rows.key(0, {"1": {"position": [2, 3]}, "2": {"position": [5, 3]}}),
		Rows.change(1, {"1": {"position": [3, 3]}})]))
	view.set_zoom(3)
	view.source.clock.jump(1)
	view.refresh(0.0)
	var start: Array = view.objects.drawn().map(func(node: ThingNode) -> Vector2: return node.position)
	var nodes: Array = view.objects.drawn()
	view.refresh(0.5)
	assert_array(view.objects.drawn()).is_equal(nodes)
	assert_float(nodes[0].position.x).is_equal(start[0].x + 8.0)
	assert_vector(nodes[1].position).is_equal(start[1])
	# On a whole screen pixel.
	view.refresh(0.1234)
	assert_float(fmod(nodes[0].position.x * 3.0, 1.0)).is_equal_approx(0.0, 0.001)
