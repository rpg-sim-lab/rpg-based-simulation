class_name RecordRowsForTests
extends RefCounted
## Small records written in a test, and the shared fixtures of the repository.


static func fixture_path(file: String) -> String:
	var root: String = ProjectSettings.globalize_path("res://")
	return root.path_join("../tests/fixtures/review_record").path_join(file).simplify_path()


static func header() -> Dictionary:
	return {"type": "header", "schema": 1, "run_id": "test", "seed": 1, "seq": 0, "t": 0, "world": {}}


static func key(tick: int, bodies: Dictionary) -> Dictionary:
	return {"type": "key", "t": tick, "bodies": bodies}


static func change(tick: int, bodies: Dictionary) -> Dictionary:
	return {"type": "tick", "t": tick, "bodies": bodies}


static func mark(tick: int, kind: String, body: int) -> Dictionary:
	return {"type": "mark", "t": tick, "kind": kind, "body": body}


## The bytes of a header and these rows, numbered with `seq` in the order given.
static func bytes(rows: Array) -> PackedByteArray:
	var lines: PackedStringArray = [JSON.stringify(header())]
	for index: int in rows.size():
		var row: Dictionary = (rows[index] as Dictionary).duplicate()
		row["seq"] = index + 1
		lines.append(JSON.stringify(row))
	return "\n".join(lines).to_utf8_buffer()


static func record(rows: Array) -> RunRecord:
	return RecordReader.read_bytes(bytes(rows)).record
