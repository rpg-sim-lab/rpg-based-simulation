class_name RecordCheck
extends RefCounted
## `--check`: one line about what was opened and drawn, and the code the program ends with.

var line: String = ""
## 0 when a record is drawn with pictures, else 1.
var code: int = 1


## `source` and `view` are null when no record was opened; `said` is the sentence on the screen.
static func of(source: Source, view: MapView, said: String) -> RecordCheck:
	var out: RecordCheck = RecordCheck.new()
	if source == null:
		out.line = "check failed: %s" % said
		return out
	var loaded: int = view.library.loaded_count()
	out.line = "check: ticks %d to %d, %d bodies, %d pictures loaded, %d pictures missing" % [
		source.record.first_tick(), source.record.last_tick(), source.picture().ids().size(),
		loaded, view.library.missing.size()]
	out.code = 0 if loaded > 0 else 1
	return out
