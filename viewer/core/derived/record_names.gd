class_name RecordNames
extends RefCounted
## How bodies, peoples, buildings and tiles are called in worked-out lines, as the web page calls them.

const UNKNOWN: String = "UNKNOWN"
## A tile is named by the building on it or on one of its four neighbours, looked for in this order.
const NEAR: Array[Vector2i] = [Vector2i(0, 0), Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]


static func body(record: RunRecord, id: Variant) -> String:
	if id == null:
		return "nobody"
	return "%s#%s" % [str(record.body_facts(id).get("kind", UNKNOWN)), str(id)]


## The people's name from the header, else its plain id; empty where the record says none.
static func people(record: RunRecord, faction_id: Variant) -> String:
	if not faction_id is String or (faction_id as String).is_empty():
		return ""
	return str(record.peoples.get(faction_id, faction_id))


static func building(record: RunRecord, id: Variant) -> String:
	for found: Dictionary in record.static_world.buildings:
		if found.get("id") == id:
			return "%s#%s" % [str(found.get("kind")), str(id)]
	return "%s#%s" % [UNKNOWN, str(id)]


static func place(record: RunRecord, tile: Variant) -> String:
	if not tile is Array:
		return "nowhere"
	var x: Variant = tile[0]
	var y: Variant = tile[1]
	for offset: Vector2i in NEAR:
		for found: Dictionary in record.static_world.buildings:
			var at: Array = found.get("position", [])
			if at.size() == 2 and at[0] == x + offset.x and at[1] == y + offset.y:
				return "%s#%s (%s,%s)" % [str(found.get("kind")), str(found.get("id")), str(x), str(y)]
	return "(%s,%s)" % [str(x), str(y)]
