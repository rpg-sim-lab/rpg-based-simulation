extends GdUnitTestSuite

const Invented: GDScript = preload("res://test/hud/invented_for_tests.gd")


func test_the_lists_of_the_viewer_have_no_fault() -> void:
	assert_array(HudLists.read().errors).is_empty()


func test_the_invented_lists_have_no_fault() -> void:
	var lists: HudLists = Invented.lists(Invented.rows())
	assert_array(lists.errors).is_empty()
	assert_int(lists.facts.size()).is_equal(6)
	assert_array((lists.pages["front"] as HudRows.Page).facts).contains_exactly(
		["glim", "quon", "vim", "pal", "crew"])


func test_each_fault_is_named_with_file_row_and_field() -> void:
	var cases: Array = [
		["pages", {"name": "p", "title": "t_front", "facts": ["glim", "nix"]},
			"pages.json, row 3 \"p\": field \"facts\": no fact \"nix\""],
		["kinds", {"name": "k", "pages": ["nix"]}, "kinds.json, row 2 \"k\": field \"pages\": no page \"nix\""],
		["facts", Invented.fact("glim", "text", {"name": "f", "form": "gauge"}),
			"facts.json, row 7 \"f\": field \"form\": no form \"gauge\""],
		["facts", Invented.fact("glim", "text", {"name": "f", "word": "nix"}),
			"facts.json, row 7 \"f\": field \"word\": no word \"nix\""],
		["facts", Invented.fact("glim", "text", {"name": "f", "colour": "red"}),
			"facts.json, row 7 \"f\": field \"colour\": no such field"],
		["facts", Invented.fact("glim", "bar", {"name": "f"}),
			"facts.json, row 7 \"f\": field \"of\": is not there, the form \"bar\" needs it"],
		["facts", Invented.fact("glim", "text", {"name": "f", "leave_out": "sometimes"}),
			"facts.json, row 7 \"f\": field \"leave_out\": not one of missing, null, both, never"],
		["facts", {"name": "f", "form": "text"}, "facts.json, row 7 \"f\": field \"value\": is not there"],
		["facts", Invented.fact("glim", "text"),
			"facts.json, row 7 \"glim\": field \"name\": there is a row of this name already"],
		["events", {"name": "e", "sentence": "t_front", "weight": 3},
			"events.json, row 1 \"e\": field \"weight\": not a text"],
		["events", {"name": "e", "sentence": "t_front", "weight": "huge"},
			"events.json, row 1 \"e\": field \"weight\": not one of big, normal, small"],
		["places", {"name": "x", "wide": "left"}, "places.json, row 1 \"x\": field \"narrow\": is not there"],
		["places", {"name": "x", "wide": "left", "narrow": "left"},
			"places.json, row 1 \"x\": field \"name\": no panel \"x\""],
		["places", {"name": "time", "wide": "middle", "narrow": "left"},
			"places.json, row 1 \"time\": field \"wide\": not one of left, right, top, bottom"],
		["places", {"name": "window", "narrow_under": "wide"},
			"places.json, row 1 \"window\": field \"narrow_under\": not a number above 0"],
		["words", "loose", "words.json, row 12: not a row of fields"],
	]
	for case: Array in cases:
		var data: Dictionary = Invented.rows()
		(data[case[0]] as Array).append(case[1])
		var lists: HudLists = Invented.lists(data)
		assert_array(lists.errors).contains([case[2]])
		# The rest is used all the same.
		assert_bool(lists.facts.has("glim") and lists.pages.has("front") and lists.kinds.has(Invented.KIND)).is_true()


func test_a_file_that_is_not_readable_or_not_there_is_named() -> void:
	var lists: HudLists = HudLists.from_texts({"facts": "[{", "pages": "{}"})
	assert_str("\n".join(lists.errors)).contains("facts.json, line 1: not readable").contains(
		"pages.json: not a list of rows").contains("words.json: is not there")


func test_a_raw_name_without_a_word_is_shown_plain() -> void:
	var words: HudWords = Invented.lists(Invented.rows()).words
	assert_str(words.text("sniffing_about")).is_equal("sniffing about")
	assert_str(words.text("gone_to_ground")).is_equal("Gone to ground")
