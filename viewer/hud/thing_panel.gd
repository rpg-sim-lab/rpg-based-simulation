class_name ThingPanel
extends PanelContainer
## One opened thing, drawn from the lists. It is given the thing and the source, asks the source for the
## values of the shown page and fetches nothing else. Who listens to `open_asked` decides what is opened.

signal open_asked(thing: Thing)

var thing: Thing = null

var _source: PanelSource = null
var _lists: HudLists = null
## The page one chose, by kind: it stays for the next thing of that kind.
var _chosen: Dictionary = {}
## What the made nodes are for: [lists, kind] of the page buttons, [lists, page] of the forms.
var _buttons_of: Array = []
var _forms_of: Array = []


func _notification(what: int) -> void:
	if what == NOTIFICATION_THEME_CHANGED:
		custom_minimum_size.x = get_theme_constant(&"width", &"panel")


func show_thing(new_thing: Thing, source: PanelSource, lists: HudLists) -> void:
	var another: bool = not new_thing.equals(thing) or source != _source
	thing = new_thing
	_source = source
	_lists = lists
	if another:
		for form: Node in $Body/Facts.get_children():
			(form as HudForm).reset()
	refresh()


## The name of the page drawn now, "" when the kind of the thing has none.
func page() -> String:
	var kind: HudRows.Kind = _kind()
	if kind == null or kind.pages.is_empty():
		return ""
	var chosen: String = _chosen.get(kind.name, "")
	return chosen if chosen in kind.pages else kind.pages[0]


func choose_page(name: String) -> void:
	var kind: HudRows.Kind = _kind()
	if kind != null:
		_chosen[kind.name] = name
		refresh()


## Draws the values as they are now.
func refresh() -> void:
	if thing == null:
		return
	($Body/Title as Label).text = _name_of(thing)
	_show_page_buttons()
	_show_facts()


func _kind() -> HudRows.Kind:
	return null if thing == null or _lists == null else _lists.kinds.get(thing.kind)


## The value that names the thing's kind, else the kind and the id.
func _name_of(named: Thing) -> String:
	var kind: HudRows.Kind = _lists.kinds.get(named.kind)
	if kind != null and kind.title_value != "":
		var title: FactValue = _source.value(named, kind.title_value)
		if title.is_known() and title.data is ThingName:
			var made: ThingName = title.data
			return "%s %d" % [_lists.words.text(made.kind), made.number]
		if title.is_known() and title.data != null:
			return _lists.words.text(str(title.data))
	# The only thing of its kind has no id.
	if named.id == null:
		return _lists.words.text(named.kind)
	var id: String = str(int(named.id)) if named.id is float else str(named.id)
	return "%s %s" % [_lists.words.text(named.kind), id]


## One button a page, when there is more than one.
func _show_page_buttons() -> void:
	var kind: HudRows.Kind = _kind()
	var row: HBoxContainer = $Body/Pages
	var wanted: Array = [_lists, kind]
	if wanted != _buttons_of:
		_buttons_of = wanted
		_drop_children(row)
		var names: Array[String] = []
		if kind != null:
			names = kind.pages
		for name: String in names:
			var button: Button = Button.new()
			button.theme_type_variation = &"link"
			button.toggle_mode = true
			button.text = _lists.words.text((_lists.pages[name] as HudRows.Page).title)
			button.set_meta(&"page", name)
			button.pressed.connect(choose_page.bind(name))
			row.add_child(button)
	row.visible = row.get_child_count() > 1
	for button: Node in row.get_children():
		(button as Button).set_pressed_no_signal(button.get_meta(&"page") == page())


func _show_facts() -> void:
	var box: VBoxContainer = $Body/Facts
	var shown: HudRows.Page = _lists.pages.get(page())
	var names: Array[String] = []
	if shown != null:
		names = shown.facts
	var wanted: Array = [_lists, shown]
	if wanted != _forms_of:
		_forms_of = wanted
		_drop_children(box)
		for name: String in names:
			var made: HudForm = HudForms.make((_lists.facts[name] as HudRows.Fact).form)
			made.open_asked.connect(open_asked.emit)
			box.add_child(made)
	for index: int in names.size():
		var fact: HudRows.Fact = _lists.facts[names[index]]
		var form: HudForm = box.get_child(index)
		form.show_value(fact, _values(fact), _lists.words)
		form.visible = not _left_out(fact, form.state)


func _values(fact: HudRows.Fact) -> FormValues:
	var out: FormValues = FormValues.new()
	out.value = _source.value(thing, fact.value)
	if fact.of != "":
		out.of = _source.value(thing, fact.of)
	out.name_of = _name_of
	return out


static func _left_out(fact: HudRows.Fact, state: HudForm.State) -> bool:
	match state:
		HudForm.State.NOT_RECORDED:
			return fact.leave_out in ["missing", "both"]
		HudForm.State.EMPTY:
			return fact.leave_out in ["null", "both"]
	return false


static func _drop_children(from: Node) -> void:
	for child: Node in from.get_children():
		from.remove_child(child)
		child.queue_free()
