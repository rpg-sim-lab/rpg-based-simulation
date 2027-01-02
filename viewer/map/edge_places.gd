class_name EdgePlaces
extends RefCounted
## Where the marks of places out of the free area stand: at its edge, on the line from its middle to the place.


## `places` are dictionaries with at least `screen` (where the place is on the screen) and `tile`. The mark, `size`
## pixels across, stays `margin` pixels inside `free`. Marks that would overlap are joined into the one whose place
## is nearest; at most `most` are given. Each is the place's dictionary plus `at` (the mark's middle), `towards`
## (a unit vector to the place) and `count`.
static func of(places: Array[Dictionary], free: Rect2, margin: float, size: float, most: int) -> Array[Dictionary]:
	var middle: Vector2 = free.get_center()
	var outside: Array = places.filter(func(place: Dictionary) -> bool: return not free.has_point(place["screen"]))
	outside.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var one: float = middle.distance_squared_to(a["screen"])
		var two: float = middle.distance_squared_to(b["screen"])
		return one < two or (one == two and a["tile"] < b["tile"]))
	var half: Vector2 = (free.size / 2.0 - Vector2.ONE * (margin + size / 2.0)).max(Vector2.ZERO)
	var out: Array[Dictionary] = []
	for place: Dictionary in outside:
		var way: Vector2 = (place["screen"] as Vector2) - middle
		var part: float = INF
		if way.x != 0.0:
			part = half.x / absf(way.x)
		if way.y != 0.0:
			part = minf(part, half.y / absf(way.y))
		var at: Vector2 = (middle + way * part).round()
		var joined: bool = false
		for mark: Dictionary in out:
			var apart: Vector2 = ((mark["at"] as Vector2) - at).abs()
			if apart.x < size and apart.y < size:
				mark["count"] += 1
				joined = true
				break
		if not joined and out.size() < most:
			var made: Dictionary = place.duplicate()
			made.merge({"at": at, "towards": way.normalized(), "count": 1})
			out.append(made)
	return out
