class_name StandIn
extends RefCounted
## Small plain pictures drawn from rows of pixels in a data file, for what has no picture.

const PATH: String = "res://data/stand_ins.json"

var _colors: Dictionary = {}
var _shapes: Dictionary = {}
var _made: Dictionary = {}


func _init(path: String = PATH) -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	_colors = data["colors"]
	_shapes = data["shapes"]


func has(shape: String) -> bool:
	return _shapes.has(shape)


## The picture of a shape; a character that names no colour is transparent.
func picture(shape: String) -> Image:
	if not _made.has(shape):
		var rows: Array = _shapes[shape]
		var image: Image = Image.create_empty((rows[0] as String).length(), rows.size(), false, Image.FORMAT_RGBA8)
		for y: int in rows.size():
			var row: String = rows[y]
			for x: int in row.length():
				if _colors.has(row[x]):
					image.set_pixel(x, y, Color.html(_colors[row[x]]))
		_made[shape] = image
	return _made[shape]
