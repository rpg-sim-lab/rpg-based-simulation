class_name NewsPanel
extends PanelContainer
## What was watched happening, the newest on top, as large as its weight. Only the rows one can see exist; they
## are filled anew when the list moves. Rows are counted in units of one height: a larger one takes more of them.
## While the list is scrolled away from the top, what is read stays where it is.

signal open_asked(thing: Thing)

const ROW: String = "res://hud/news_row.tscn"
## Where a row keeps the id of what it shows.
const EVENT_ID: StringName = &"event_id"

## The name of a picture in the list of events -> its texture or null; not set where there is no art.
var picture_of: Callable = Callable()
## It shares a narrow column with an opened thing and may then be lower.
var beside: bool = false:
	set(value):
		beside = value
		_keep_least_height()

var _source: PanelSource = null
var _lists: HudLists = null
## As the source gave it: the oldest first. Shown the other way round.
var _events: Array[WorldEvent] = []
## Units above each shown row, and all of them at the end.
var _tops: PackedInt32Array = PackedInt32Array([0])
## event id -> its place among the shown rows
var _at: Dictionary = {}
## event id -> the units it takes, asked once
var _units: Dictionary = {}
var _seen: SeenRows = null
## [shown tick, scroll, size of the place] the rows were last filled for; empty to fill them again.
var _drawn: Array = []


func setup(source: PanelSource, lists: HudLists) -> void:
	_source = source
	_lists = lists
	($Body/Title as Label).text = lists.words.text("news")
	($Body/Empty as Label).text = lists.words.text("nothing_yet")
	_seen = SeenRows.new(_area(), _scroll(), _new_row, _show_at)
	(_area()).resized.connect(_fit)
	_scroll().value_changed.connect(_on_scrolled)
	gui_input.connect(_on_input)


func _notification(what: int) -> void:
	if what == NOTIFICATION_THEME_CHANGED:
		custom_minimum_size.x = get_theme_constant(&"width", theme_type_variation)
		_keep_least_height()


func _keep_least_height() -> void:
	var name: StringName = &"least_height_beside" if beside else &"least_height"
	custom_minimum_size.y = get_theme_constant(name, theme_type_variation)


## Draws what is watched as it is now; nothing is done while that is the same.
func sync() -> void:
	var events: Array[WorldEvent] = _source.events()
	if not is_same(events, _events):
		_take(events)
	_fill()


## The rows that show something now, from the top.
func shown_rows() -> Array[Button]:
	var out: Array[Button] = []
	out.assign(_seen.shown())
	return out


## How many rows were made.
func made_rows() -> int:
	return _seen.made()


func scroll_to(units: int) -> void:
	_scroll().value = units


func scrolled() -> int:
	return int(_scroll().value)


func _area() -> Control:
	return $Body/List/Rows


func _scroll() -> VScrollBar:
	return $Body/List/Scroll


func _unit_height() -> int:
	return maxi(1, get_theme_constant(&"row_height", theme_type_variation))


## The event shown as row `at`, counted from the top.
func _event(at: int) -> WorldEvent:
	return _events[_events.size() - 1 - at]


func _take(events: Array[WorldEvent]) -> void:
	var read: Array[Array] = _read_now()
	_events = events
	_tops = PackedInt32Array([0])
	_at = {}
	var sum: int = 0
	for at: int in events.size():
		var event: WorldEvent = _event(at)
		if not _units.has(event.id):
			var variation: StringName = _variation(event)
			_units[event.id] = maxi(1, get_theme_constant(&"units", variation))
		sum += _units[event.id]
		_tops.append(sum)
		_at[event.id] = at
	var scroll: VScrollBar = _scroll()
	var was_at_top: bool = scroll.value <= 0.0
	var to: int = int(scroll.value)
	# The first row read before that is still there keeps its place.
	for pair: Array in read:
		if _at.has(pair[0]):
			to = _tops[_at[pair[0]]] - pair[1]
			break
	_seen.lay(_tops, _unit_height())
	scroll.set_value_no_signal(0 if was_at_top else to)
	($Body/Empty as Label).visible = events.is_empty()
	($Body/List as Control).visible = not events.is_empty()
	_drawn = []


## [event id, units from the top edge of the list] of the rows one sees now.
func _read_now() -> Array[Array]:
	var out: Array[Array] = []
	var from: int = int(_scroll().value)
	for row: Button in shown_rows():
		var id: String = row.get_meta(EVENT_ID)
		if _at.has(id):
			out.append([id, _tops[_at[id]] - from])
	return out


func _variation(event: WorldEvent) -> StringName:
	return StringName("news_" + _source.weight(event))


func _fit() -> void:
	_seen.fit()
	_fill()


func _on_scrolled(_to: float) -> void:
	_fill()


func _fill() -> void:
	var wanted: Array = [_source.shown_tick(), int(_scroll().value), _area().size]
	if wanted == _drawn:
		return
	_drawn = wanted
	_seen.fill()


func _new_row() -> Button:
	var made: Button = (load(ROW) as PackedScene).instantiate()
	made.pressed.connect(_on_row_pressed.bind(made))
	return made


func _show_at(row: Control, at: int) -> void:
	_show_event(row as Button, _event(at))


func _show_event(row: Button, event: WorldEvent) -> void:
	row.set_meta(EVENT_ID, event.id)
	var variation: StringName = _variation(event)
	row.theme_type_variation = variation
	var sentence: Label = row.get_node("Margin/Line/Words/Sentence")
	sentence.theme_type_variation = StringName(variation + "_text")
	sentence.text = HudTelling.text_of(HudTelling.sentence(Thing.new(Thing.EVENT, event.id), _source, _lists))
	var when: Label = row.get_node("Margin/Line/Words/When")
	when.text = HudTelling.day_and_tick(_source.moment(event.tick), _lists.words)
	# The whole sentence also where the row cuts it off.
	row.tooltip_text = _lists.words.text("over_news").format({"sentence": sentence.text, "when": when.text})
	var picture: TextureRect = row.get_node("Margin/Line/Picture")
	picture.texture = _texture(event.kind)
	picture.visible = picture.texture != null
	picture.custom_minimum_size.x = get_theme_constant(&"picture", theme_type_variation)
	picture.custom_minimum_size.y = get_theme_constant(&"picture", theme_type_variation)
	# What happens after the shown tick was watched already, and is told more faintly.
	var later: bool = event.tick > _source.shown_tick()
	row.modulate = get_theme_color(&"later" if later else &"now", theme_type_variation)


func _texture(kind: String) -> Texture2D:
	var listed: HudRows.Event = _lists.events.get(kind)
	if listed == null or listed.picture == "" or not picture_of.is_valid():
		return null
	return picture_of.call(listed.picture)


func _on_row_pressed(row: Button) -> void:
	open_asked.emit(Thing.new(Thing.EVENT, row.get_meta(EVENT_ID)))


## The wheel over the panel moves the list and is the map's never.
func _on_input(event: InputEvent) -> void:
	var button: InputEventMouseButton = event as InputEventMouseButton
	if button == null or not button.pressed:
		return
	if button.button_index in [MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_UP]:
		_seen.wheel(event, maxi(1, get_theme_constant(&"wheel_units", theme_type_variation)))
		accept_event()
