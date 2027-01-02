class_name RecordTail
extends RefCounted
## One record file, opened, and what is written to it afterwards. A packed file does not grow.

## Null when the file was refused.
var record: RunRecord = null
## Why there is no record, or why nothing more is taken; else empty.
var refusal: String = ""

var _path: String = ""
var _feed: RecordFeed = null
var _read: int = 0


func _init(path: String) -> void:
	_path = path
	if path.ends_with(".gz"):
		var result: RecordReader.Result = RecordReader.read_file(path)
		record = result.record
		refusal = result.refusal
		return
	var file: FileAccess = FileAccess.open(path, FileAccess.READ)
	if file == null:
		refusal = "The file cannot be opened: %s" % path
		return
	if file.get_length() > RecordReader.MAX_PLAIN_BYTES:
		refusal = RecordReader.too_big(RecordReader.MAX_PLAIN_BYTES)
		return
	_feed = RecordFeed.new()
	_take(file)
	if _feed.record == null:
		_feed.finish()
	record = _feed.record
	refusal = _feed.refusal


## Takes what was added since the last call.
func read_more() -> void:
	if _feed == null or record == null or record.is_closed() or not refusal.is_empty():
		return
	var file: FileAccess = FileAccess.open(_path, FileAccess.READ)
	if file == null or file.get_length() <= _read:
		return
	file.seek(_read)
	_take(file)
	refusal = _feed.refusal


func _take(file: FileAccess) -> void:
	var data: PackedByteArray = file.get_buffer(file.get_length() - _read)
	_read += data.size()
	_feed.append(data)
