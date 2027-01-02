class_name ArtLibrary
extends RefCounted
## The pictures of one export, found by the names the record uses. Reads the manifest and the names once.
## A missing picture is `null`: the caller draws a stand-in. Whatever is missing is named once.

const SCHEMA_VERSION: int = 1
const PNG_START: Array[int] = [0x89, 0x50, 0x4e, 0x47]

## Why there are no pictures; empty when the export was read.
var problem: String = ""
## What was named as missing, each once.
var missing: Dictionary = {}

var _folder: String = ""
var _rules: GroundRules = null
## Key -> {detail ("" for none) -> file name}.
var _files: Dictionary = {}
## Key -> {values, default}.
var _details: Dictionary = {}
var _keys: Dictionary = {}
var _aliases: Dictionary = {}
## File name -> Image, or null for a file that cannot be read.
var _images: Dictionary = {}


func _init(folder: String, rules: GroundRules) -> void:
	_folder = folder
	_rules = rules
	_read_names(_json("names.json"))
	_read_manifest(_json("runtime_manifest.json"))
	if not problem.is_empty():
		print("pictures: %s Everything is drawn as a stand-in." % problem)


## The key of a recorded name: prefix plus the name, then an alias of a key; empty when nobody knows it.
func key_for(prefix: String, recorded: String) -> String:
	var key: String = prefix + normalized(recorded)
	if _keys.has(key):
		return key
	return _aliases.get(key, "")


static func normalized(recorded: String) -> String:
	return recorded.to_lower().replace(" ", "_").replace("-", "_")


## The declared variants of a key; empty for a key with one picture.
func values(key: String) -> Array:
	return _details.get(key, {}).get("values", [])


func has_entry(key: String) -> bool:
	return _files.has(key)


## The picture of a key for a tile: the picked variant, else the default one; `null` when there is none.
func picture(key: String, tile: Vector2i = Vector2i.ZERO) -> Image:
	var slots: Dictionary = _files.get(key, {})
	if _details.has(key):
		var picked: Image = variant(key, _rules.pick(key, tile.x, tile.y, values(key)))
		return picked if picked != null else variant(key, _details[key]["default"])
	return _image(slots[""]) if slots.has("") else null


## One declared variant of a key, or `null`.
func variant(key: String, detail: String) -> Image:
	var slots: Dictionary = _files.get(key, {})
	return _image(slots[detail]) if slots.has(detail) else null


## How many picture files have been read so far.
func loaded_count() -> int:
	return _images.values().filter(func(image: Variant) -> bool: return image != null).size()


func report_missing(what: String) -> void:
	if not missing.has(what):
		missing[what] = true
		print("no picture for %s" % what)


func _json(name: String) -> Variant:
	var path: String = _folder.path_join(name)
	if not FileAccess.file_exists(path):
		return null
	return JSON.parse_string(FileAccess.get_file_as_string(path))


func _read_manifest(manifest: Variant) -> void:
	if not manifest is Dictionary:
		problem = "There is no manifest in %s (run tools/get_art.py)." % _folder
		return
	var version: Variant = manifest.get("schema_version")
	if not (version is float and int(version) == SCHEMA_VERSION):
		problem = "Manifest version %s: this viewer reads version %d." % [str(version), SCHEMA_VERSION]
		return
	for entry: Dictionary in manifest.get("entries", []):
		var key: String = entry["visual_key"]
		_keys[key] = true
		if not _files.has(key):
			_files[key] = {}
		_files[key][entry.get("detail", "")] = entry["file"]
	for detail: Dictionary in manifest.get("details", []):
		_details[detail["visual_key"]] = detail


func _read_names(names: Variant) -> void:
	if not names is Dictionary:
		return
	for entry: Dictionary in names.get("entries", []):
		var key: String = entry["visual_key"]
		_keys[key] = true
		for alias: String in entry.get("aliases", []):
			_aliases[alias] = key


func _image(file: String) -> Image:
	if not _images.has(file):
		_images[file] = _read_png(file)
	return _images[file]


## From the bytes, not through the editor's import.
func _read_png(file: String) -> Image:
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(_folder.path_join(file))
	var image: Image = Image.new()
	if bytes.size() < 8 or Array(bytes.slice(0, 4)) != Array(PNG_START) or image.load_png_from_buffer(bytes) != OK:
		report_missing("%s (missing or damaged file)" % file)
		return null
	image.convert(Image.FORMAT_RGBA8)
	return image
