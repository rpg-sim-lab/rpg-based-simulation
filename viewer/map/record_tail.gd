class_name RecordTail
extends RefCounted
## One record file, opened, and what is written to it afterwards. A packed file does not grow. A long file is
## read on a worker thread: while `loading`, ask `poll` until it says the reading is done, and then `record` and
## `refusal` stand. A reading must be waited for (`poll` or `wait`) before the program ends.

## A file with more plain text than this is read beside the frames.
const AT_ONCE_BYTES: int = 8 * 1024 * 1024

## Null when the file was refused, and while it is read.
var record: RunRecord = null
## Why there is no record, or why nothing more is taken; else empty.
var refusal: String = ""
var loading: bool = false
var watch: ReadingWatch = ReadingWatch.new()

var _path: String = ""
var _feed: RecordFeed = null
var _read: int = 0
var _task: int = -1
## Written by the worker, taken after it has been waited for.
var _result: RecordReader.Result = null


func _init(path: String, at_once_bytes: int = AT_ONCE_BYTES) -> void:
	_path = path
	var size: int = RecordReader.plain_size(path)
	# A file that cannot be read at all is refused at once.
	if size <= at_once_bytes or size > RecordReader.MAX_PLAIN_BYTES:
		_work()
		_take_result()
		return
	loading = true
	_task = WorkerThreadPool.add_task(_work)


## True when there is nothing left to wait for.
func poll() -> bool:
	if loading and WorkerThreadPool.is_task_completed(_task):
		wait()
	return not loading


## Holds the caller until the reading is done.
func wait() -> void:
	if not loading:
		return
	WorkerThreadPool.wait_for_task_completion(_task)
	loading = false
	_take_result()


## The reading stops at its next line; it must still be polled or waited for.
func give_up() -> void:
	watch.give_up = true


## Takes what was added since the last call.
func read_more() -> void:
	if _feed == null or record == null or record.is_closed() or not refusal.is_empty():
		return
	var file: FileAccess = FileAccess.open(_path, FileAccess.READ)
	if file == null or file.get_length() <= _read:
		return
	file.seek(_read)
	var data: PackedByteArray = file.get_buffer(file.get_length() - _read)
	_read += data.size()
	_feed.append(data)
	refusal = _feed.refusal


func _work() -> void:
	_result = RecordReader.read_file(_path, RecordReader.MAX_PLAIN_BYTES, watch, not _path.ends_with(".gz"))


func _take_result() -> void:
	record = _result.record
	refusal = _result.refusal
	_feed = _result.feed
	_read = _result.bytes_read
	_result = null
