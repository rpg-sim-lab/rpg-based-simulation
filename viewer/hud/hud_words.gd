class_name HudWords
extends RefCounted
## The one place where a key or a raw name of the record becomes a word on screen.

## The words the forms themselves need.
const NOT_RECORDED: String = "not_recorded"
const EMPTY: String = "none"
const MORE: String = "and_more"

var _texts: Dictionary = {}


func add(key: String, words: String) -> void:
	_texts[key] = words


func has(key: String) -> bool:
	return _texts.has(key)


## The listed word, else the plain name.
func text(key: String) -> String:
	return _texts[key] if _texts.has(key) else plain(key)


## Without underscores, the first letter big.
static func plain(raw: String) -> String:
	var spaced: String = raw.replace("_", " ")
	return spaced.left(1).to_upper() + spaced.substr(1)
