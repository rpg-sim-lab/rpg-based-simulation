class_name LaunchWords
extends RefCounted
## The words after `--` of the command line. Words that cannot be taken are a refusal, and nothing is opened.

const USAGE: String = "-- --record <file> [--tick <number>] [--check]"

## Empty when no record was named.
var record: String = ""
## The tick to jump to, or null.
var tick: Variant = null
## For the build: open, draw once, say what was drawn and end.
var check: bool = false
## Why the words were not taken; empty when all were.
var refusal: String = ""


static func read(words: PackedStringArray) -> LaunchWords:
	var out: LaunchWords = LaunchWords.new()
	# Known before anything is refused: a check ends the program even when its other words are wrong.
	out.check = "--check" in words
	var at: int = 0
	var good: bool = true
	while good and at < words.size():
		var word: String = words[at]
		var value: String = words[at + 1] if at + 1 < words.size() else ""
		if value.begins_with("--"):
			value = ""
		match word:
			"--check":
				at += 1
			"--record":
				good = not value.is_empty()
				out.record = value
				at += 2
			"--tick":
				good = value.is_valid_int()
				out.tick = value.to_int()
				at += 2
			_:
				good = false
	# A tick and a check are of a record.
	if not good or (out.record.is_empty() and (out.check or out.tick != null)):
		out.refusal = "The words on the command line were not understood. Use: %s" % USAGE
	return out
