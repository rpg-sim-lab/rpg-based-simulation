class_name MapPick
extends RefCounted
## What lies at a point of the map, among the things shown: bodies before buildings, of each the front one as
## drawn. A picture counts as large as `least` map pixels at least. Ground, places and resources are nothing.
## Godot's `Area2D` is not used: the lists in drawing order are already there and the map needs no physics.


## `bodies` are the entries of `BodyLooks`, `standing` those of `ObjectPlaces`, both as shown now.
static func at(point: Vector2, least: float, bodies: Array, standing: Array) -> Thing:
	var body: Variant = _front(point, least, bodies, "")
	if body != null:
		return Thing.new(Thing.CREATURE, body)
	var building: Variant = _front(point, least, standing, "building")
	return null if building == null else Thing.new(Thing.BUILDING, building)


## The id of the front entry under the point: by foot line, on one line by id. `family` "" takes all.
static func _front(point: Vector2, least: float, entries: Array, family: String) -> Variant:
	var found: Dictionary = {}
	for entry: Dictionary in entries:
		if family != "" and entry.get("family") != family:
			continue
		var rect: Rect2 = OpenedLayer._rect(entry)
		var grow: Vector2 = (Vector2(least, least) - rect.size).max(Vector2.ZERO) / 2.0
		rect = rect.grow_individual(grow.x, grow.y, grow.x, grow.y)
		if rect.has_point(point) and (found.is_empty() or BodyLooks.in_front(found, entry)):
			found = entry
	return found.get("id")
