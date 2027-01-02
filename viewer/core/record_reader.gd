class_name RecordReader
extends RefCounted
## Turns the bytes of a review record (docs/observability/review_record.md) into a RunRecord, or says why not.
## Reads as the web reader does (frontend/src/lib/reviewRecord/record.ts).

const SCHEMA_VERSION: int = 1
## A record whose plain text is longer than this is refused.
const MAX_PLAIN_BYTES: int = 60 * 1024 * 1024


class Result:
	extends RefCounted
	var record: RunRecord = null
	## Empty when the record was read, else why it was refused.
	var refusal: String = ""


static func read_file(path: String, max_bytes: int = MAX_PLAIN_BYTES) -> Result:
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		return _refuse("The file cannot be opened: %s" % path)
	if file.get_length() > max_bytes:
		return _refuse(_too_big(max_bytes))
	return read_bytes(file.get_buffer(file.get_length()), max_bytes)


static func read_bytes(data: PackedByteArray, max_bytes: int = MAX_PLAIN_BYTES) -> Result:
	var plain: PackedByteArray = data
	if data.size() >= 18 and data[0] == 0x1f and data[1] == 0x8b:
		# The last four bytes of a gzip file are the length of its plain text.
		if data.decode_u32(data.size() - 4) > max_bytes:
			return _refuse(_too_big(max_bytes))
		plain = data.decompress_dynamic(max_bytes, FileAccess.COMPRESSION_GZIP)
		if plain.is_empty():
			return _refuse("The packed file is damaged and cannot be unpacked.")
	if plain.size() > max_bytes:
		return _refuse(_too_big(max_bytes))
	return _read_lines(plain)


static func _read_lines(plain: PackedByteArray) -> Result:
	var record: RunRecord = null
	var bad: int = 0
	var start: int = 0
	var json: JSON = JSON.new()
	while start < plain.size():
		var end: int = plain.find(10, start)
		if end < 0:
			end = plain.size()
		var line: String = plain.slice(start, end).get_string_from_utf8()
		start = end + 1
		var row: Variant = null
		if json.parse(line) == OK:
			row = _whole(json.data)
		if not _usable(row):
			bad += 1
		elif record != null:
			record.add_row(row as Dictionary)
		else:
			var refusal: String = _header_refusal(row as Dictionary)
			if not refusal.is_empty():
				return _refuse(refusal)
			record = RunRecord.new(row as Dictionary)
	if record == null:
		return _refuse(_not_a_record())
	record.bad_lines = bad
	var result: Result = Result.new()
	result.record = record
	return result


static func _header_refusal(header: Dictionary) -> String:
	var type: Variant = header.get("type")
	if type is String and type == "footer":
		return "This run recorded no tick: the file holds only a footer."
	if not (type is String and type == "header"):
		return _not_a_record()
	var schema: Variant = header.get("schema")
	if not (schema is int and schema == SCHEMA_VERSION):
		return "Schema version %s: this viewer reads version %d." % [str(schema), SCHEMA_VERSION]
	return ""


## A damaged line can still be valid JSON: a row without what its type needs is as unreadable as a cut one.
static func _usable(row: Variant) -> bool:
	if not row is Dictionary:
		return false
	var fields: Dictionary = row
	match fields.get("type"):
		"key", "tick":
			return fields.get("t") is int and fields.get("bodies") is Dictionary
		"body":
			return fields.get("id") is int and fields.has("kind")
		"mark":
			return fields.get("t") is int
	return true


## JSON gives every number as a float. Ids, ticks and tiles are made whole here, once, and what was read
## is made read-only, so that nothing that shows it can change it.
static func _whole(value: Variant) -> Variant:
	if value is float:
		var number: float = value
		return int(number) if number == floorf(number) else value
	if value is Array:
		var list: Array = value
		for index: int in list.size():
			list[index] = _whole(list[index])
		list.make_read_only()
	elif value is Dictionary:
		var table: Dictionary = value
		for key: Variant in table.keys():
			table[key] = _whole(table[key])
		table.make_read_only()
	return value


static func _not_a_record() -> String:
	return "This is not a review record: the first line is not a header."


static func _too_big(max_bytes: int) -> String:
	return "The record is larger than %d MB: too big to open." % int(max_bytes / (1024.0 * 1024.0))


static func _refuse(why: String) -> Result:
	var result: Result = Result.new()
	result.refusal = why
	return result
