class_name OpenedPlaces
extends RefCounted
## Where on the map an opened thing is at the tick of a picture. No nodes. The answer depends on the record and the
## tick alone.
## The place of an event is asked of the source and handed in.

## The tile to mark: of a creature outside, or of an event. Null when none.
var tile: Variant = null
## True when `tile` is a creature's: it is marked at its feet, not around the tile.
var at_feet: bool = false
## The id of the building to mark, or null.
var building: Variant = null
## Of an opened people: Vector2i tile -> true, and building id -> true.
var people: String = ""
var member_tiles: Dictionary = {}
var member_buildings: Dictionary = {}


## `buildings` holds the ids of the buildings of the world as keys; `event_place` is the source's `place` of an
## opened event.
static func of(thing: Thing, picture: WorldPicture, record: RunRecord, buildings: Dictionary,
		event_place: FactValue = null) -> OpenedPlaces:
	var out: OpenedPlaces = OpenedPlaces.new()
	if thing == null:
		return out
	match thing.kind:
		Thing.EVENT:
			if event_place != null and event_place.data is Array:
				out.tile = Vector2i(int(event_place.data[0]), int(event_place.data[1]))
		Thing.BUILDING:
			if buildings.has(thing.id):
				out.building = thing.id
		Thing.CREATURE:
			out._creature(thing.id, picture, record, buildings)
		Thing.PEOPLE:
			out._members(str(thing.id), picture, buildings)
	return out


func _creature(id: int, picture: WorldPicture, record: RunRecord, buildings: Dictionary) -> void:
	if picture.is_gap:
		return
	at_feet = true
	if not picture.has_body(id):
		tile = _last_tile(record, id, picture.tick)
		return
	var fields: Dictionary = picture.fields(id)
	var house: Variant = fields.get("lodged_in")
	if house != null and buildings.has(house):
		building = house
	elif fields.get("position") is Array:
		tile = Vector2i(int(fields["position"][0]), int(fields["position"][1]))


## Where a body was that has no rows any more: by the latest mark of its death or its going. Null for one that
## was never there yet, or whose tile the record does not know.
static func _last_tile(record: RunRecord, id: int, until: int) -> Variant:
	var left: int = -1
	for tick: int in record.mark_ticks():
		if tick > until or tick <= left:
			continue
		for mark: Dictionary in record.marks_at(tick):
			if str(mark.get("kind")) in ["death", "gone"] and mark.get("body") == id:
				left = tick
	if left < 0:
		return null
	# On the tick it went, no row may name it any more.
	for tick: int in [left, left - 1]:
		var position: FactValue = BodyTrack.position_at(record, id, tick)
		if position.is_known() and position.data is Array:
			return Vector2i(int(position.data[0]), int(position.data[1]))
	return null


## The living members of a people.
func _members(id: String, picture: WorldPicture, buildings: Dictionary) -> void:
	people = id
	for body: int in picture.ids():
		var fields: Dictionary = picture.fields(body)
		if str(fields.get("faction_id")) != id or PictureBuilder.is_dead(fields):
			continue
		var house: Variant = fields.get("lodged_in")
		if house != null and buildings.has(house):
			member_buildings[house] = true
		elif fields.get("position") is Array:
			member_tiles[Vector2i(int(fields["position"][0]), int(fields["position"][1]))] = true
