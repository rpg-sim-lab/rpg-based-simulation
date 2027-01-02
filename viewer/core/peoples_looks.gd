class_name PeoplesLooks
extends RefCounted
## The one table of how a people looks, the same in every world: its colour and its dot shape. Map and HUD read it
## here and nowhere else. A people that is not in it is unknown: grey and hollow.

const PATH: String = "res://core/data/peoples_looks.json"

## The dark edge around a people's colour.
var outline: Color = Color.BLACK

var _table: Dictionary = {}
## [shape, colour] -> the dot, made once.
var _dots: Dictionary = {}


static func read(path: String = PATH) -> PeoplesLooks:
	var out: PeoplesLooks = PeoplesLooks.new()
	out._table = JSON.parse_string(FileAccess.get_file_as_string(path))
	out.outline = Color.html(out._table["outline"])
	return out


func knows(people: String) -> bool:
	return (_table["peoples"] as Dictionary).has(people)


func color_of(people: String) -> Color:
	if not knows(people):
		return Color.html(_table["unknown"]["color"])
	return Color.html(_table["colors"][_table["peoples"][people]["color"]])


func shape_name(people: String) -> String:
	return _table["peoples"][people]["shape"] if knows(people) else _table["unknown"]["shape"]


## The rows of a dot shape: `X` the edge, `o` the people's colour, `.` nothing.
func shape_rows(name: String) -> Array:
	return _table["shapes"][name]


## The dot of a people; of one that is not in the table, the unknown one.
func dot(people: String) -> Image:
	return _picture(shape_name(people), color_of(people))


## The dot everybody has while the map does not tell the peoples apart.
func plain_dot() -> Image:
	return _picture(_table["plain"]["shape"], Color.html(_table["plain"]["color"]))


func _picture(shape: String, color: Color) -> Image:
	var key: Array = [shape, color]
	if not _dots.has(key):
		var rows: Array = shape_rows(shape)
		var image: Image = Image.create_empty((rows[0] as String).length(), rows.size(), false, Image.FORMAT_RGBA8)
		for y: int in rows.size():
			for x: int in (rows[y] as String).length():
				match (rows[y] as String)[x]:
					"X":
						image.set_pixel(x, y, outline)
					"o":
						image.set_pixel(x, y, color)
		_dots[key] = image
	return _dots[key]
