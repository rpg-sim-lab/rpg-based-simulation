class_name KeyList
extends RefCounted
## The one list of keys of map and HUD (core/data/keys.json): what is asked for -> the key's Godot name.

const PATH: String = "res://core/data/keys.json"


## action name -> keycode
static func read(path: String = PATH) -> Dictionary:
	var out: Dictionary = {}
	var listed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if listed is Dictionary:
		for action: String in listed:
			out[action] = OS.find_keycode_from_string(listed[action])
	return out
