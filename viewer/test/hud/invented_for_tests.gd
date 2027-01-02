extends RefCounted
## Invented kinds, pages, facts and values, so that nothing of the real world can be a special case in code.

const KIND: String = "zorb"


## A source whose values are set by the test; it notes what it was asked for.
class Invented:
	extends PanelSource
	## "kind id name" -> the value; what is not here is not recorded.
	var held: Dictionary = {}
	var asked: Array[String] = []

	func put(thing: Thing, name: String, data: Variant) -> void:
		held["%s %s %s" % [thing.kind, thing.id, name]] = data

	func value(thing: Thing, name: String) -> FactValue:
		asked.append(name)
		var key: String = "%s %s %s" % [thing.kind, thing.id, name]
		return FactValue.known(held[key]) if held.has(key) else FactValue.not_recorded()


static func zorb(id: int) -> Thing:
	return Thing.new(KIND, id)


static func fact(name: String, form: String, extra: Dictionary = {}) -> Dictionary:
	var out: Dictionary = {"name": name, "value": name + "_v", "form": form, "word": "w_" + name}
	out.merge(extra, true)
	return out


## The lists as data, to be changed by a test before they are read.
static func rows() -> Dictionary:
	var facts: Array = [
		fact("glim", "text"),
		fact("quon", "number"),
		fact("vim", "bar", {"of": "vim_full_v"}),
		fact("pal", "link"),
		fact("crew", "links"),
		fact("murk", "text"),
	]
	var words: Array = [
		{"name": "not_recorded", "text": "not recorded"},
		{"name": "none", "text": "none"},
		{"name": "t_front", "text": "Front"},
		{"name": "t_back", "text": "Deep"},
		{"name": "sniffing_about", "text": "sniffing about"},
	]
	for row: Dictionary in facts:
		words.append({"name": row["word"], "text": (row["name"] as String).capitalize()})
	return {
		"words": words,
		"facts": facts,
		"pages": [
			{"name": "front", "title": "t_front", "facts": ["glim", "quon", "vim", "pal", "crew"]},
			{"name": "deep", "title": "t_back", "facts": ["murk"]},
		],
		"kinds": [{"name": KIND, "pages": ["front", "deep"], "title_value": "label_v"}],
		"events": [],
		"places": [],
	}


static func lists(data: Dictionary) -> HudLists:
	var texts: Dictionary = {}
	for list: String in data:
		texts[list] = JSON.stringify(data[list])
	return HudLists.from_texts(texts)


## Zorb 1 has every value, zorb 2 has every value empty, zorb 3 has none.
static func source() -> Invented:
	var out: Invented = Invented.new()
	var full: Thing = zorb(1)
	out.put(full, "label_v", "Brall 1")
	out.put(full, "glim_v", "sniffing_about")
	out.put(full, "quon_v", 7.0)
	out.put(full, "vim_v", 12.0)
	out.put(full, "vim_full_v", 20.0)
	out.put(full, "pal_v", zorb(2))
	out.put(full, "crew_v", [zorb(2), zorb(3)])
	out.put(full, "murk_v", "deep_thing")
	var empty: Thing = zorb(2)
	out.put(empty, "label_v", "Brall 2")
	for name: String in ["glim_v", "quon_v", "vim_v", "pal_v", "murk_v"]:
		out.put(empty, name, null)
	out.put(empty, "vim_full_v", 20.0)
	out.put(empty, "crew_v", [])
	return out
