class_name BesideProgram
extends RefCounted
## What is found next to the built program, and where the pictures are. One place decides both.

const EXAMPLE: String = "example.review_record.jsonl.gz"
const ART: String = "art"
const MANIFEST: String = "runtime_manifest.json"


static func folder() -> String:
	return OS.get_executable_path().get_base_dir()


## The example record in `beside`, or empty when there is none.
static func example(beside: String) -> String:
	var path: String = beside.path_join(EXAMPLE)
	return path if FileAccess.file_exists(path) else ""


## The pictures of the project when they are there, else the folder `art` beside the program. With neither,
## the place to name: the project's in the editor, beside the program in a built one.
static func art_folder(beside: String, in_project: String = MapView.ART_FOLDER) -> String:
	var next_to: String = beside.path_join(ART)
	for place: String in [in_project, next_to]:
		if FileAccess.file_exists(place.path_join(MANIFEST)):
			return place
	return in_project if OS.has_feature("editor") else next_to
