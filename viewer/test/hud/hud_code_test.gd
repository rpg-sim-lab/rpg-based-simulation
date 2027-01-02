extends GdUnitTestSuite
## No code or scene of the HUD holds a name of a list, a colour or a size: lists and theme hold them.

const Invented: GDScript = preload("res://test/hud/invented_for_tests.gd")
## Words of the list format, of the theme variations and of the forms, which code may well hold.
const OWN_WORDS: Array[String] = [
	"name", "value", "form", "of", "word", "sentence", "picture", "leave_out", "title", "facts", "pages",
	"title_value", "weight", "links", "wide", "narrow", "text", "words", "kinds", "events", "places", "page",
	"number", "bar", "link", "panel", "quiet", "missing", "bar_good", "never", "null", "none", "not_recorded",
	# The places list: its fields, the row of the window, the panels and the parts of the screen.
	"kind", "fact", "narrow_under", "narrow_share", "window", "opened", "time", "news", "left", "right", "top", "bottom",
]
## Names the core gives that the real lists will have, before they have them.
const CORE_NAMES: Array[String] = [
	"hp", "max_hp", "level", "role", "goal", "alive", "alive_change", "death", "kills", "creature", "people",
	"building", "event", "world",
]
const LOOKS: String = "Color\\(|Color\\.|#[0-9a-fA-F]{6}|Vector2i?\\(|font_size|theme_override|add_theme_|offset_"
const SET_SIZE: String = "(custom_minimum_size|size)(\\.[xy])?\\s*=\\s*-?[0-9]"


func test_no_code_or_scene_holds_a_name_a_colour_or_a_size() -> void:
	var names: Array[String] = CORE_NAMES.duplicate()
	for lists: HudLists in [HudLists.read(), Invented.lists(Invented.rows())]:
		for listed: Dictionary in [lists.kinds, lists.pages, lists.facts, lists.events, lists.places]:
			names.append_array(listed.keys())
		for fact: HudRows.Fact in lists.facts.values():
			names.append_array([fact.value, fact.of])
	var files: Array[String] = []
	_collect("res://hud", files)
	assert_int(files.size()).is_greater(10)
	var found: Array[String] = []
	for path: String in files:
		for fault: String in _faults(FileAccess.get_file_as_string(path), names):
			found.append("%s: %s" % [path, fault])
	assert_array(found).is_empty()


func test_the_check_finds_what_it_looks_for() -> void:
	var planted: String = "x = \"glim\"\ny = Color(1, 0, 0)\ncustom_minimum_size.x = 40"
	assert_array(_faults(planted, ["glim"])).has_size(3)


func _faults(text: String, names: Array[String]) -> Array[String]:
	var out: Array[String] = []
	for pattern: String in [LOOKS, SET_SIZE]:
		for hit: RegExMatch in RegEx.create_from_string(pattern).search_all(text):
			out.append(hit.get_string())
	for hit: RegExMatch in RegEx.create_from_string("\"([A-Za-z0-9_]+)\"").search_all(text):
		var quoted: String = hit.get_string(1)
		if quoted in names and not quoted in OWN_WORDS:
			out.append(quoted)
	return out


func _collect(folder: String, into: Array[String]) -> void:
	for name: String in DirAccess.get_files_at(folder):
		if name.get_extension() in ["gd", "tscn"]:
			into.append(folder.path_join(name))
	for name: String in DirAccess.get_directories_at(folder):
		if name != "lists":
			_collect(folder.path_join(name), into)
