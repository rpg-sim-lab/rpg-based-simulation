class_name Hud
extends CanvasLayer
## The HUD of one shown run: puts the panels where the places list says, decides which thing and which source
## each gets, and tells the map which area is free. Containers do the layout; a control that takes the mouse
## keeps it from the map.

## The free area has another place or size.
signal free_area_changed

const SCENE: String = "res://hud/hud.tscn"

var source: Source = null
var shared: SharedState = null
var lists: HudLists = null
## Panel name of the places list -> the node that is placed. Another panel is one more entry.
var panels: Dictionary = {}
var thing_panel: ThingPanel = null
var number_panel: NumberPanel = null
var time_bar: TimeBar = null
var news: NewsPanel = null
## How often the panels were drawn again.
var refreshes: int = 0

var _asks: PanelSource = null
var _scroll: ScrollContainer = ScrollContainer.new()
var _dirty: bool = true


static func make(of: Source, state: SharedState, with: HudLists = HudLists.read()) -> Hud:
	var out: Hud = (load(SCENE) as PackedScene).instantiate()
	out.setup(of, state, with)
	return out


## The thing a word of the picture tools names: `<kind>:<id>`, or `<kind>` alone for the only one of its kind.
## An id that is no whole number is a name, as of a people.
static func thing_of(word: String) -> Thing:
	var parts: PackedStringArray = word.split(":")
	if parts.size() < 2:
		return Thing.new(parts[0], null)
	var id: Variant = parts[1]
	if parts[1].is_valid_int():
		id = parts[1].to_int()
	return Thing.new(parts[0], id)


func setup(of: Source, state: SharedState, with: HudLists) -> void:
	source = of
	shared = state
	lists = with
	_asks = PanelSource.new(of)
	source.event_rules = lists.event_rules()
	_make_panels()
	source.picture_changed.connect(mark)
	shared.opened_changed.connect(mark)
	shared.filter_changed.connect(_on_filter_changed)
	($Root as Control).resized.connect(mark)
	_free().item_rect_changed.connect(free_area_changed.emit)


func _ready() -> void:
	refresh()


func _process(_delta: float) -> void:
	# The clock tells no change of speed and a growing file no new end: the bar looks at them itself.
	time_bar.sync()
	if _dirty:
		refresh()


## Something shown may be old: it is drawn again with the next frame.
func mark() -> void:
	_dirty = true


func refresh() -> void:
	_dirty = false
	refreshes += 1
	_show_opened()
	_show_number()
	news.sync()
	time_bar.sync()
	_place()


## Opens a thing from wherever it is asked. An event is opened at its moment: the clock and the map go there.
func open(thing: Thing) -> void:
	if thing.kind == Thing.EVENT:
		var moment: Array = _asks.event_moment(thing)
		if not moment.is_empty():
			shared.open_event(thing, moment[0], moment[1])
			return
	shared.open(thing)


## Opens a thing on one of its pages.
func open_page(thing: Thing, page: String) -> void:
	if page != "":
		thing_panel.prefer(thing.kind, page)
	open(thing)
	# The thing may be open already, on another page.
	mark()


## What the mouse over a mark of the map says: its row of the list of events and its moment; "" without a row.
func mark_text(kind: String, tick: int) -> String:
	var row: HudRows.Event = lists.events.get(kind)
	if row == null or row.over == "":
		return ""
	var when: String = HudTelling.day_and_tick(_asks.moment(tick), lists.words)
	return lists.words.text(row.over).format({"when": when})


## Draws and lays out now what waits for the next frame.
func settle() -> void:
	if _dirty:
		refresh()
	sort_now()


## The name of a picture in the list of events -> its texture or null.
func set_pictures(of: Callable) -> void:
	news.picture_of = of
	mark()


## Lays the containers out now and not with the next frame, so that the free area can be asked at once.
func sort_now() -> void:
	($Root as Control).propagate_notification(Container.NOTIFICATION_SORT_CHILDREN)


## What of the window no panel covers.
func free_area() -> Rect2:
	var root: Control = $Root
	return _free().get_global_rect() if root.visible else get_viewport().get_visible_rect()


func toggle_hidden() -> void:
	var root: Control = $Root
	root.visible = not root.visible
	free_area_changed.emit()


func is_narrow() -> bool:
	var window: HudRows.Place = lists.places.get("window")
	return window != null and ($Root as Control).size.x < window.narrow_under


func _on_filter_changed(_name: String) -> void:
	mark()


func _free() -> Control:
	return $Root/Margin/Column/Middle/Free


func _part(name: String) -> Container:
	# Only the screen's own parts: a panel may hold nodes of the same names.
	var column: Node = $Root/Margin/Column
	var at: NodePath = NodePath(name.capitalize())
	return column.get_node(at) if column.has_node(at) else column.get_node(^"Middle").get_node(at)


func _make_panels() -> void:
	thing_panel = (load("res://hud/thing_panel.tscn") as PackedScene).instantiate()
	thing_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	thing_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	thing_panel.open_asked.connect(open)
	thing_panel.back_asked.connect(shared.back)
	thing_panel.go_to_asked.connect(shared.go_to)
	thing_panel.filter_of = shared.filter
	thing_panel.filter_asked.connect(shared.set_filter)
	# As tall as its page with all of its long list; in less room the list gets shorter, and only a page that is
	# still higher scrolls inside the place.
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	thing_panel.minimum_size_changed.connect(_fit_opened)
	# A container lets the wheel through by itself; this one is the panel.
	_scroll.mouse_filter = Control.MOUSE_FILTER_STOP
	_scroll.add_child(thing_panel)
	number_panel = (load("res://hud/number_panel.tscn") as PackedScene).instantiate()
	number_panel.page_asked.connect(open_page)
	news = (load("res://hud/news_panel.tscn") as PackedScene).instantiate()
	news.size_flags_vertical = Control.SIZE_EXPAND_FILL
	news.setup(_asks, lists)
	news.open_asked.connect(open)
	time_bar = (load("res://hud/time_bar.tscn") as PackedScene).instantiate()
	time_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	time_bar.setup(source, lists)
	panels = {"opened": _scroll, "number": number_panel, "news": news, "time": time_bar}


func _show_opened() -> void:
	var thing: Thing = shared.shown()
	_scroll.visible = thing != null
	if thing == null:
		return
	if not thing.equals(thing_panel.thing):
		_scroll.scroll_vertical = 0
	thing_panel.creature = shared.last_creature
	thing_panel.can_go_back = shared.can_go_back()
	thing_panel.tight = is_narrow()
	thing_panel.show_thing(thing, _asks, lists)
	_fit_opened()


## The place grows no higher than what it shows; the rest of the column is the map's again.
func _fit_opened() -> void:
	_scroll.custom_maximum_size.y = thing_panel.get_combined_minimum_size().y + thing_panel.missing_height()


func _show_number() -> void:
	var row: HudRows.Place = lists.places.get("number")
	var fact: HudRows.Fact = null if row == null else lists.facts.get(row.fact)
	number_panel.visible = fact != null
	if fact != null:
		number_panel.show_number(Thing.new(row.kind, null), _asks, fact, lists.words)
		number_panel.show_sign(row, row.sign_of != "" and shared.filter(row.sign_of, false) == true, lists.words)


## Each panel of the list into the part of the screen it names, in the order of the list.
func _place() -> void:
	var narrow: bool = is_narrow()
	var taken: Dictionary = {}
	for name: String in lists.places:
		var row: HudRows.Place = lists.places[name]
		var panel: Control = panels.get(name)
		if panel == null:
			continue
		# Godot hands the wheel up to the window past a control that takes the mouse, unless told not to.
		panel.mouse_force_pass_scroll_events = false
		var part: Container = _part(row.narrow if narrow else row.wide)
		if panel.get_parent() != part:
			if panel.get_parent() != null:
				panel.get_parent().remove_child(panel)
			part.add_child(panel)
		var at: int = taken.get(part, 0)
		part.move_child(panel, at)
		taken[part] = at + 1
		# Panels of one column share its height by these parts.
		panel.size_flags_stretch_ratio = row.narrow_share if narrow and row.narrow_share > 0 else 1.0
	news.beside = narrow and _scroll.visible
	# An empty column takes no room.
	for name: String in ["left", "right"]:
		var column: Container = _part(name)
		column.visible = column.get_children().any(func(child: Control) -> bool: return child.visible)


func _notification(what: int) -> void:
	# A panel that no row placed has no parent to free it.
	if what == NOTIFICATION_PREDELETE:
		for panel: Variant in panels.values():
			if is_instance_valid(panel) and (panel as Node).get_parent() == null:
				(panel as Node).free()
