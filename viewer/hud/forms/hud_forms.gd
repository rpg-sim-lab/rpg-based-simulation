class_name HudForms
extends RefCounted
## The one table of forms. A new form is one scene and one row here.

const SCENES: Dictionary = {
	"text": "res://hud/forms/text_form.tscn",
	"number": "res://hud/forms/number_form.tscn",
	"bar": "res://hud/forms/bar_form.tscn",
	"link": "res://hud/forms/link_form.tscn",
	"links": "res://hud/forms/links_form.tscn",
	"change": "res://hud/forms/change_form.tscn",
	"when": "res://hud/forms/when_form.tscn",
	"line": "res://hud/forms/line_form.tscn",
	"compare": "res://hud/forms/compare_form.tscn",
	"rows": "res://hud/forms/rows_form.tscn",
	"switch": "res://hud/forms/switch_form.tscn",
	"names": "res://hud/forms/names_form.tscn",
	"part": "res://hud/forms/part_form.tscn",
}
## Forms that show a value against a second one (`of`).
const NEEDING_OF: Array[String] = ["bar"]
## Forms whose value is a switch of the map, asked of the shared state and not of the source.
const OF_STATE: Array[String] = ["switch"]


static func make(form: String) -> HudForm:
	return (load(SCENES[form]) as PackedScene).instantiate() as HudForm
