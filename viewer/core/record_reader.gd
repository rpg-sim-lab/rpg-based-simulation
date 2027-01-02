class_name RecordReader
extends RefCounted
## Turns the bytes of a review record (docs/observability/review_record.md) into a RunRecord, or says why not.
## Reads as the web reader does (frontend/src/lib/reviewRecord/record.ts).

const SCHEMA_VERSION: int = 1
## A record whose plain text is longer than this is refused. The recorder ends a file at 200 MB.
const MAX_PLAIN_BYTES: int = 210 * 1024 * 1024
## A plain file is read in pieces of this size.
const PIECE_BYTES: int = 4 * 1024 * 1024


class Result:
	extends RefCounted
	var record: RunRecord = null
	## Empty when the record was read, else why it was refused.
	var refusal: String = ""
	## Of a growing file: what takes the rest of it, and how many bytes it has had.
	var feed: RecordFeed = null
	var bytes_read: int = 0


## With `grows` the file is plain text that may still be written: its last line waits for its end once the
## header is in, and the result carries the feed that takes the rest.
static func read_file(path: String, max_bytes: int = MAX_PLAIN_BYTES, watch: ReadingWatch = null,
		grows: bool = false) -> Result:
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		return _refuse("The file cannot be opened: %s" % path)
	var length: int = file.get_length()
	if length > max_bytes:
		return _refuse(too_big(max_bytes))
	if not grows and _is_packed(file.get_buffer(mini(length, 18))):
		file.seek(0)
		return read_bytes(file.get_buffer(length), max_bytes, watch)
	file.seek(0)
	if watch != null:
		watch.total = length
	var feed: RecordFeed = RecordFeed.new(max_bytes, watch)
	var at: int = 0
	while at < length and feed.refusal.is_empty() and not (watch != null and watch.give_up):
		var piece: PackedByteArray = file.get_buffer(mini(PIECE_BYTES, length - at))
		if piece.is_empty():
			break
		at += piece.size()
		feed.append(piece)
	var result: Result = _result(feed, grows and feed.record != null)
	result.bytes_read = at
	if grows:
		result.feed = feed
	return result


static func read_bytes(data: PackedByteArray, max_bytes: int = MAX_PLAIN_BYTES,
		watch: ReadingWatch = null) -> Result:
	var plain: PackedByteArray = data
	if _is_packed(data):
		# The last four bytes of a gzip file are the length of its plain text.
		if data.decode_u32(data.size() - 4) > max_bytes:
			return _refuse(too_big(max_bytes))
		plain = data.decompress_dynamic(max_bytes, FileAccess.COMPRESSION_GZIP)
		if plain.is_empty():
			return _refuse("The packed file is damaged and cannot be unpacked.")
	if plain.size() > max_bytes:
		return _refuse(too_big(max_bytes))
	if watch != null:
		watch.total = plain.size()
	# The size is checked above, on the whole text.
	var feed: RecordFeed = RecordFeed.new(plain.size(), watch)
	feed.append(plain)
	return _result(feed, false)


## How long the plain text of the file is: what a packed file says of itself; -1 when it cannot be opened.
static func plain_size(path: String) -> int:
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		return -1
	var length: int = file.get_length()
	if not _is_packed(file.get_buffer(mini(length, 18))):
		return length
	file.seek(length - 4)
	return maxi(length, file.get_32())


static func _is_packed(data: PackedByteArray) -> bool:
	return data.size() >= 18 and data[0] == 0x1f and data[1] == 0x8b


static func _result(feed: RecordFeed, grows_on: bool) -> Result:
	if not grows_on:
		feed.finish()
	if not feed.refusal.is_empty():
		return _refuse(feed.refusal)
	var result: Result = Result.new()
	result.record = feed.record
	return result


static func header_refusal(header: Dictionary) -> String:
	var type: Variant = header.get("type")
	if type is String and type == "footer":
		return "This run recorded no tick: the file holds only a footer."
	if not (type is String and type == "header"):
		return not_a_record()
	var schema: Variant = header.get("schema")
	if not (schema is int and schema == SCHEMA_VERSION):
		return "Schema version %s: this viewer reads version %d." % [str(schema), SCHEMA_VERSION]
	return ""


## A key or change row: most of a record, and what is read again when a picture asks.
static func is_tick_row(row: Variant) -> bool:
	if not row is Dictionary:
		return false
	var type: Variant = (row as Dictionary).get("type")
	return type is String and (type == "key" or type == "tick")


## The numbers of a row itself, as `whole` would make them; what is below them stays as read.
static func whole_numbers(row: Dictionary) -> void:
	for name: Variant in ["t", "seq"]:
		if row.get(name) is float:
			row[name] = whole(row[name])


## body id -> its fields, of a key or change row.
static func bodies_of(row: Dictionary) -> Dictionary:
	var bodies: Dictionary = {}
	var written: Dictionary = row["bodies"]
	for id: String in written:
		if written[id] is Dictionary:
			bodies[id.to_int()] = written[id]
	return bodies


## A damaged line can still be valid JSON: a row without what its type needs is as unreadable as a cut one.
static func usable(row: Variant) -> bool:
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
static func whole(value: Variant) -> Variant:
	if value is float:
		var number: float = value
		return int(number) if number == floorf(number) else value
	if value is Array:
		var list: Array = value
		# Lists and tables are changed where they are: only a number has to be put back. A call for each
		# number is most of the time a row takes to read.
		for index: int in list.size():
			var item: Variant = list[index]
			if item is float:
				if item == floorf(item):
					list[index] = int(item)
			elif item is Array or item is Dictionary:
				whole(item)
		list.make_read_only()
	elif value is Dictionary:
		var table: Dictionary = value
		for key: Variant in table:
			var item: Variant = table[key]
			if item is float:
				if item == floorf(item):
					table[key] = int(item)
			elif item is Array or item is Dictionary:
				whole(item)
		table.make_read_only()
	return value


static func not_a_record() -> String:
	return "This is not a review record: the first line is not a header."


static func too_big(max_bytes: int) -> String:
	return "The record is larger than %d MB: too big to open." % int(max_bytes / (1024.0 * 1024.0))


static func _refuse(why: String) -> Result:
	var result: Result = Result.new()
	result.refusal = why
	return result
