class_name ExportForTests
extends RefCounted
## A small made-up export: one-colour pictures, a manifest and names, written into a folder.

var folder: String = ""

var _entries: Array = []
var _details: Dictionary = {}
var _names: Dictionary = {}


func _init(into: String) -> void:
	folder = into


static func plain(color: Color, width: int = 16, height: int = 16) -> Image:
	var image: Image = Image.create_empty(width, height, false, Image.FORMAT_RGBA8)
	image.fill(color)
	return image


## The repository's own ground rules.
static func rules() -> GroundRules:
	return GroundRules.read(ground_file("ground_rules.json"))


static func ground_file(name: String) -> String:
	return ProjectSettings.globalize_path("res://").path_join("../visual_assets/ground").path_join(name)


func add(key: String, image: Image, detail: String = "") -> void:
	var file: String = "%d.png" % _entries.size()
	image.save_png(folder.path_join(file))
	_add_entry(key, file, detail)


## A listed picture whose file is not there, or holds no picture.
func add_broken(key: String, bytes: String = "") -> void:
	var file: String = "%d.png" % _entries.size()
	if not bytes.is_empty():
		FileAccess.open(folder.path_join(file), FileAccess.WRITE).store_string(bytes)
	_add_entry(key, file, "")


func named(key: String, aliases: Array = []) -> void:
	_names[key] = aliases


func write(version: int = 1) -> ExportForTests:
	var entries: Array = _names.keys().map(func(key: String) -> Dictionary:
		return {"visual_key": key, "aliases": _names[key]})
	_store("runtime_manifest.json",
		{"schema_version": version, "entries": _entries, "details": _details.values()})
	_store("names.json", {"entries": entries})
	return self


func library() -> ArtLibrary:
	return ArtLibrary.new(folder, rules())


func _add_entry(key: String, file: String, detail: String) -> void:
	var entry: Dictionary = {"visual_key": key, "file": file}
	if not detail.is_empty():
		entry["detail"] = detail
		if not _details.has(key):
			_details[key] = {"visual_key": key, "values": [], "default": detail}
		_details[key]["values"].append(detail)
	_entries.append(entry)


func _store(name: String, data: Dictionary) -> void:
	FileAccess.open(folder.path_join(name), FileAccess.WRITE).store_string(JSON.stringify(data))
