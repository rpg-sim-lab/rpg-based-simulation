class_name StaticWorld
extends RefCounted
## The world as it was at the start of the run: terrain, buildings, resource nodes and places.

const NO_TERRAIN: int = -1

var width: int = 0
var height: int = 0
var names: Array = []
## One name index a tile, row by row from tile (0, 0); NO_TERRAIN where there is none.
var terrain: PackedInt32Array = []
var buildings: Array = []
var nodes: Array = []
var places: Array = []


func _init(world: Dictionary) -> void:
	buildings = world.get("buildings", [])
	nodes = world.get("nodes", [])
	places = world.get("places", [])
	var ground: Variant = world.get("terrain")
	if not ground is Dictionary:
		return
	width = ground.get("width", 0)
	height = ground.get("height", 0)
	names = ground.get("names", [])
	terrain.resize(width * height)
	terrain.fill(NO_TERRAIN)
	var runs: Array = ground.get("runs", [])
	var tile: int = 0
	for index: int in range(0, runs.size() - 1, 2):
		var end: int = mini(tile + int(runs[index + 1]), terrain.size())
		while tile < end:
			terrain[tile] = runs[index]
			tile += 1


## The terrain name of a tile; empty outside the map and where there is no terrain.
func terrain_at(x: int, y: int) -> String:
	if x < 0 or y < 0 or x >= width or y >= height:
		return ""
	var index: int = terrain[y * width + x]
	return "" if index < 0 or index >= names.size() else str(names[index])
