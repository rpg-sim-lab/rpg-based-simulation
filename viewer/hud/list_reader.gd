class_name ListReader
extends RefCounted
## Reads one list file: a JSON array of rows, each with a `name` that no other row of the file has.
## What is wrong is told as a sentence with file, row and field; the good rows are given.

enum Type { TEXT, TEXTS, NUMBER, FLAG }

var errors: Array[String] = []


## `fields`: field name -> Type. A row without one of `required`, or with a wrong type there, is dropped.
## Each row given holds only good, known fields, and under `WHERE` the words that name it in a sentence.
const WHERE: String = " where"


func rows(file: String, text: String, fields: Dictionary, required: Array[String]) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var json: JSON = JSON.new()
	if json.parse(text) != OK:
		errors.append("%s, line %d: not readable: %s" % [file, json.get_error_line() + 1,json.get_error_message()])
		return out
	if not json.data is Array:
		errors.append("%s: not a list of rows" % file)
		return out
	var names: Dictionary = {}
	var listed: Array = json.data
	for index: int in listed.size():
		var where: String = "%s, row %d" % [file, index + 1]
		if not listed[index] is Dictionary:
			errors.append("%s: not a row of fields" % where)
			continue
		var row: Dictionary = listed[index]
		if row.get("name") is String:
			where += " \"%s\"" % row["name"]
		var good: Dictionary = _checked(where, row, fields, required)
		if good.is_empty():
			continue
		if names.has(good["name"]):
			errors.append("%s: field \"name\": there is a row of this name already" % where)
			continue
		names[good["name"]] = true
		good[WHERE] = where
		out.append(good)
	return out


## The good fields of a row, empty when the row cannot be used.
func _checked(where: String, row: Dictionary, fields: Dictionary, required: Array[String]) -> Dictionary:
	var good: Dictionary = {}
	for field: String in row:
		if not fields.has(field):
			errors.append("%s: field \"%s\": no such field" % [where, field])
		elif not _fits(row[field], fields[field]):
			var wanted: String = ["a text", "a list of texts", "a number above 0", "true or false"][fields[field]]
			errors.append("%s: field \"%s\": not %s" % [where, field, wanted])
		else:
			good[field] = row[field]
	var whole: bool = true
	for field: String in required:
		if not row.has(field):
			errors.append("%s: field \"%s\": is not there" % [where, field])
		whole = whole and good.has(field)
	return good if whole else {}


static func _fits(value: Variant, type: Type) -> bool:
	if type == Type.TEXT:
		return value is String and value != ""
	if type == Type.NUMBER:
		return value is float and value > 0
	if type == Type.FLAG:
		return value is bool
	if not value is Array:
		return false
	for item: Variant in value:
		if not item is String:
			return false
	return true
