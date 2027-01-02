class_name ThingPanel
extends PanelContainer
## One opened thing, drawn from the lists. It is given the thing and the source, asks the source for the
## values of the shown page and fetches nothing else. Who listens to `open_asked` decides what is opened.

signal open_asked(thing: Thing)
signal back_asked
signal go_to_asked(tile: Vector2i)
## A switch of the map on a page was pressed.
signal filter_asked(name: String, on: bool)

## The moves of `HudLists.MOVES` that open another thing -> how far from the shown one.
const STEPS: Dictionary = {"previous": -1, "next": 1}

var thing: Thing = null
## The id of the creature opened last, for previous and next; null for none.
var creature: Variant = null
## There is something to go back to.
var can_go_back: bool = false
## Height is scarce: the forms of the page are told.
var tight: bool = false
## (name) -> whether that switch of the map is on; not set where there is no map.
var filter_of: Callable = Callable()

## The one table of how a people looks, and the pictures made from it.
var _looks: PeoplesLooks = PeoplesLooks.read()
var _dots: Dictionary = {}
var _source: PanelSource = null
var _lists: HudLists = null
## The page one chose, by kind: it stays for the next thing of that kind.
var _chosen: Dictionary = {}
## What the made nodes are for: [lists, kind] of the page buttons, [lists, page] of the forms.
var _buttons_of: Array = []
var _forms_of: Array = []
## [lists, kind] of the buttons of the head.
var _moves_of: Array = []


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


## The page to show for things of a kind from now on, as if it had been chosen.
func prefer(kind: String, name: String) -> void:
	_chosen[kind] = name


## Draws the values as they are now.
func refresh() -> void:
	if thing == null:
		return
	_show_head()
	($Body/Title as Label).text = _name_of(thing)
	_show_page_buttons()
	_show_facts()


## How much higher than it must be the page would be with all it has to show.
func missing_height() -> float:
	var out: float = 0.0
	for form: Node in $Body/Facts.get_children():
		if (form as HudForm).visible:
			out += (form as HudForm).missing_height()
	return out


func _kind() -> HudRows.Kind:
	return null if thing == null or _lists == null else _lists.kinds.get(thing.kind)


func _name_of(named: Thing) -> String:
	return HudTelling.name_of(named, _source, _lists)


## Back, when there is a way back, and the moves of the kind; a move with nowhere to go is not to be pressed.
func _show_head() -> void:
	var kind: HudRows.Kind = _kind()
	var row: HBoxContainer = $Body/Head
	var wanted: Array = [_lists, kind]
	if wanted != _moves_of:
		_moves_of = wanted
		_drop_children(row)
		row.add_child(_head_button("back", back_asked.emit))
		var moves: Array[String] = []
		if kind != null:
			moves = kind.moves
		for move: String in moves:
			row.add_child(_head_button(move, _move.bind(move)))
	var any: bool = false
	for node: Node in row.get_children():
		var button: Button = node
		var move: String = button.get_meta(&"move")
		if move == "back":
			button.visible = can_go_back
		else:
			button.disabled = _target(move) == null
		any = any or button.visible
	row.visible = any


func _head_button(move: String, on_press: Callable) -> Button:
	var button: Button = Button.new()
	button.theme_type_variation = &"move"
	button.text = _lists.words.text(move)
	button.set_meta(&"move", move)
	button.pressed.connect(func() -> void: on_press.call())
	return button


## Where a move leads: a thing to open, a tile for the map, or null for nowhere.
func _target(move: String) -> Variant:
	if STEPS.has(move):
		return _source.beside(thing, STEPS[move], creature)
	return _source.place(thing)


func _move(move: String) -> void:
	var to: Variant = _target(move)
	if to is Thing:
		open_asked.emit(to)
	elif to != null:
		go_to_asked.emit(to)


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
			made.switched.connect(_on_switched.bind((_lists.facts[name] as HudRows.Fact).value))
			box.add_child(made)
		if not names.is_empty():
			var last: HudForm = box.get_child(names.size() - 1)
			last.size_flags_vertical = Control.SIZE_EXPAND_FILL
			last.grow()
	for index: int in names.size():
		var fact: HudRows.Fact = _lists.facts[names[index]]
		var form: HudForm = box.get_child(index)
		form.tight = tight
		form.show_value(fact, _values(fact), _lists.words)
		form.visible = not _left_out(fact, form.state)


func _values(fact: HudRows.Fact) -> FormValues:
	var out: FormValues = FormValues.new()
	if fact.form in HudForms.OF_STATE:
		out.value = FactValue.known(filter_of.is_valid() and filter_of.call(fact.value) == true)
	else:
		out.value = _source.value(thing, fact.value)
	if fact.of != "":
		out.of = _source.value(thing, fact.of)
	out.name_of = _name_of
	out.value_of = _source.value
	out.dot_of = _dot_of
	out.until = _source.end_tick()
	return out


func _on_switched(on: bool, name: String) -> void:
	filter_asked.emit(name, on)


func _dot_of(named: Thing) -> Texture2D:
	if named.kind != Thing.PEOPLE:
		return null
	if not _dots.has(named.id):
		_dots[named.id] = ImageTexture.create_from_image(_looks.dot(named.id))
	return _dots[named.id]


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
