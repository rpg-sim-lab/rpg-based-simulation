class_name RunParts
extends RefCounted
## What is made of one opened record: its source, its map, its camera and its HUD. The program adds the map and
## the HUD and drives them.

var source: Source = null
var view: MapView = null
var camera: MapCamera = null
var hud: Hud = null

## The map point that is shown first.
var _middle: Vector2 = Vector2.ZERO


## `tick` is a whole number to jump to, or null.
static func of(record: RunRecord, tick: Variant, art_folder: String, screen: Vector2) -> RunParts:
	var out: RunParts = RunParts.new()
	out.source = Source.new(record)
	if tick != null:
		out.source.clock.jump(tick)
	out.view = MapView.new()
	out.view.setup(out.source, SharedState.new(out.source.clock), art_folder)
	var tile: int = out.view.tile_pixels
	var world: Vector2 = Vector2(record.static_world.width, record.static_world.height) * tile
	out.camera = MapCamera.new(out.view.looks, world, screen)
	out._middle = _middle_of_bodies(out.source.picture(), world, tile)
	out.camera.center_on(out._middle)
	out.hud = Hud.make(out.source, out.view.shared)
	out.hud.set_pictures(out.view.event_picture)
	return out


## For after the HUD is in the tree: what is shown first stands in the middle of what no panel covers.
func center_in_free_area() -> void:
	hud.sort_now()
	camera.center_on(_middle, hud.free_area().get_center())


## The middle of all bodies of the shown tick; the middle of the world when there is none.
static func _middle_of_bodies(picture: WorldPicture, world: Vector2, tile: int) -> Vector2:
	var sum: Vector2 = Vector2.ZERO
	var count: int = 0
	for id: int in picture.ids():
		var position: Variant = picture.fields(id).get("position")
		if position is Array:
			sum += (Vector2(position[0], position[1]) + Vector2(0.5, 0.5)) * tile
			count += 1
	return world / 2.0 if count == 0 else sum / count
