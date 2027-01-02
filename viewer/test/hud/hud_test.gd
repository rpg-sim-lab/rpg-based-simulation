extends GdUnitTestSuite
## The HUD as a whole: places, time bar, number alive and who gets a press. Invented lists where nothing else is
## said.

const Invented: GDScript = preload("res://test/hud/invented_for_tests.gd")
const Rows = preload("../core/record_rows_for_tests.gd")
const WIDE: Vector2i = Vector2i(1280, 720)
const NARROW: Vector2i = Vector2i(900, 700)


class Heard:
	extends Node
	var events: Array[InputEvent] = []

	func _unhandled_input(event: InputEvent) -> void:
		events.append(event)


func test_the_panels_stand_where_the_places_list_says_and_are_swapped_by_it_alone() -> void:
	for case: Array in [
			[WIDE, "right", "left", "Right", "Left"], [WIDE, "left", "right", "Left", "Right"],
			[NARROW, "right", "left", "Right", "Left"], [NARROW, "left", "right", "Left", "Right"]]:
		var lists: HudLists = HudLists.read()
		var narrow: bool = case[0] == NARROW
		var opened: HudRows.Place = lists.places["opened"]
		var news: HudRows.Place = lists.places["news"]
		opened.set("narrow" if narrow else "wide", case[1])
		news.set("narrow" if narrow else "wide", case[2])
		var hud: Hud = _hud(case[0], _record(3, true), lists)
		var other: PanelContainer = PanelContainer.new()
		hud.panels["news"] = other
		hud.shared.open(Thing.new(Thing.CREATURE, 1))
		hud.refresh()
		assert_str(str(hud.thing_panel.get_parent().get_parent().name)).is_equal(case[3])
		assert_str(str(other.get_parent().name)).is_equal(case[4])


func test_on_a_narrow_window_the_news_stands_below_the_opened_thing() -> void:
	var hud: Hud = _hud(NARROW, _record(3, true))
	var other: PanelContainer = PanelContainer.new()
	hud.panels["news"] = other
	hud.shared.open(Thing.new(Thing.CREATURE, 1))
	hud.refresh()
	assert_bool(hud.is_narrow()).is_true()
	assert_object(other.get_parent()).is_same(hud.thing_panel.get_parent().get_parent())
	assert_int(other.get_index()).is_equal(1)


func test_no_panel_covers_another_and_a_long_page_scrolls_in_its_place() -> void:
	for size: Vector2i in [WIDE, NARROW, Vector2i(1920, 1080)]:
		var lists: HudLists = HudLists.read()
		var long: Array[String] = []
		for turn: int in 40:
			long.append("level")
		(lists.pages["creature_first"] as HudRows.Page).facts = long
		var hud: Hud = _hud(size, _record(3, true), lists)
		hud.shared.open(Thing.new(Thing.CREATURE, 1))
		hud.refresh()
		await get_tree().process_frame
		await get_tree().process_frame
		var window: Rect2 = Rect2(Vector2.ZERO, size)
		var placed: Array[Control] = [hud.number_panel, hud.thing_panel.get_parent(), hud.time_bar]
		for panel: Control in placed:
			assert_bool(window.encloses(panel.get_global_rect())).is_true()
			assert_bool(panel.get_global_rect().intersects(hud.free_area())).is_false()
			for other: Control in placed:
				if other != panel:
					assert_bool(panel.get_global_rect().intersects(other.get_global_rect())).is_false()
		var scroll: ScrollContainer = hud.thing_panel.get_parent()
		assert_float(hud.thing_panel.size.y).is_greater(scroll.size.y)


func test_a_short_page_takes_only_its_height_and_leaves_the_rest_to_the_map() -> void:
	var hud: Hud = _hud(WIDE, _record(3, true))
	var view: SubViewport = hud.get_parent()
	var heard: Heard = Heard.new()
	view.add_child(heard)
	hud.shared.open(Thing.new(Thing.CREATURE, 1))
	hud.refresh()
	await get_tree().process_frame
	await get_tree().process_frame
	var scroll: ScrollContainer = hud.thing_panel.get_parent()
	assert_float(scroll.size.y).is_equal_approx(hud.thing_panel.get_combined_minimum_size().y, 1.0)
	var column: Control = scroll.get_parent()
	assert_float(scroll.size.y).is_less(column.size.y)
	var under: Vector2 = Vector2(scroll.get_global_rect().get_center().x, column.get_global_rect().end.y - 4.0)
	_click(view, under, MOUSE_BUTTON_WHEEL_DOWN)
	assert_array(_buttons(heard)).has_size(2)


func test_the_number_alive_is_shown_and_a_press_on_it_opens_the_world() -> void:
	var hud: Hud = _hud(WIDE, _record(3, true))
	var figure: Button = hud.number_panel.get_node("Figure")
	assert_str(figure.text).is_equal("Alive: 2")
	figure.pressed.emit()
	hud.refresh()
	assert_str(hud.shared.shown().kind).is_equal(Thing.WORLD)
	assert_str((hud.thing_panel.get_node("Body/Title") as Label).text).is_equal("World")
	assert_array(_texts(hud)).contains(["Alive", "2", "Change in a day", "not recorded", "Who is alive", "Creature 1"])


func test_the_same_tick_of_a_closed_and_of_a_growing_file_gives_the_same_texts() -> void:
	var shown: Array = []
	for closed: bool in [true, false]:
		var hud: Hud = _hud(WIDE, _record(5, closed))
		hud.source.clock.jump(3)
		hud.shared.open(Thing.new(Thing.CREATURE, 1))
		hud.refresh()
		shown.append(_texts(hud))
	assert_array(shown[0]).contains(["Health", "7 / 10"])
	assert_array(shown[1]).is_equal(shown[0])


func test_keys_buttons_and_slider_agree_and_stay_in_the_recorded_ticks() -> void:
	var hud: Hud = _hud(WIDE, _record(20, true))
	var clock: PlayClock = hud.source.clock
	var track: HSlider = hud.time_bar.get_node("Row/Track")
	var play: Button = hud.time_bar.get_node("Row/Play")
	assert_float(track.min_value).is_equal(0.0)
	assert_float(track.max_value).is_equal(19.0)
	track.value = 7.0
	assert_int(clock.tick).is_equal(7)
	assert_bool(clock.playing).is_false()
	(hud.time_bar.get_node("Row/Forward") as Button).pressed.emit()
	assert_float(track.value).is_equal(8.0)
	(hud.time_bar.get_node("Row/Faster") as Button).pressed.emit()
	assert_str((hud.time_bar.get_node("Row/Speed") as Label).text).is_equal("2x")
	play.pressed.emit()
	assert_bool(clock.playing).is_true()
	assert_str(play.text).contains("Pause")
	# A drag keeps the clock playing.
	track.value = 100.0
	assert_int(clock.tick).is_equal(19)
	clock.jump(4)
	clock.play()
	track.value = 2.0
	assert_bool(clock.playing).is_true()
	# What the keys change is on the bar with the next frame.
	clock.pause()
	clock.set_speed(8)
	hud.time_bar.sync()
	assert_str(play.text).contains("Play")
	assert_str((hud.time_bar.get_node("Row/Speed") as Label).text).is_equal("8x")
	(hud.time_bar.get_node("Row/Now") as Button).pressed.emit()
	assert_int(clock.tick).is_equal(19)
	assert_str((hud.time_bar.get_node("Row/When") as Label).text).is_equal("Day 1, tick 19")


func test_the_slider_stays_under_the_hand_while_it_is_held() -> void:
	var hud: Hud = _hud(WIDE, _record(20, true))
	var track: HSlider = hud.time_bar.get_node("Row/Track")
	track.drag_started.emit()
	track.set_value_no_signal(5.0)
	hud.source.clock.jump(11)
	hud.time_bar.sync()
	assert_float(track.value).is_equal(5.0)
	track.drag_ended.emit(true)
	hud.time_bar.sync()
	assert_float(track.value).is_equal(11.0)


func test_the_gaps_of_the_record_are_marked_on_the_slider() -> void:
	var rows: Array = [Rows.key(0, {}), Rows.change(1, {}), Rows.change(5, {}), Rows.key(6, {}), Rows.change(7, {})]
	var hud: Hud = _hud(WIDE, Rows.record(rows))
	await get_tree().process_frame
	var marks: Array[Rect2] = hud.time_bar.gap_marks()
	assert_int(marks.size()).is_equal(1)
	var track: HSlider = hud.time_bar.get_node("Row/Track")
	assert_float(marks[0].position.x).is_between(0.0, track.size.x / 2.0)
	assert_float(marks[0].end.x).is_between(track.size.x / 2.0, track.size.x)


func test_a_press_and_the_wheel_over_a_panel_do_not_reach_the_map() -> void:
	var hud: Hud = _hud(WIDE, _record(3, true))
	var view: SubViewport = hud.get_parent()
	var heard: Heard = Heard.new()
	view.add_child(heard)
	hud.shared.open(Thing.new(Thing.CREATURE, 1))
	hud.refresh()
	await get_tree().process_frame
	await get_tree().process_frame
	var over: Array[Vector2] = [
		hud.number_panel.get_global_rect().get_center(), hud.time_bar.get_global_rect().get_center(),
		(hud.thing_panel.get_parent() as Control).get_global_rect().get_center()]
	for at: Vector2 in over:
		for button: MouseButton in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_WHEEL_DOWN]:
			_click(view, at, button)
	assert_array(_buttons(heard)).is_empty()
	_click(view, hud.free_area().get_center(), MOUSE_BUTTON_WHEEL_DOWN)
	assert_array(_buttons(heard)).has_size(2)
	# Hidden, the HUD lets everything through and the whole window is free.
	heard.events.clear()
	hud.toggle_hidden()
	assert_that(hud.free_area()).is_equal(Rect2(Vector2.ZERO, WIDE))
	for at: Vector2 in over:
		_click(view, at, MOUSE_BUTTON_LEFT)
	assert_array(_buttons(heard)).has_size(6)


func test_no_control_takes_the_keys() -> void:
	var hud: Hud = _hud(WIDE, _record(3, true))
	hud.shared.open(Thing.new(Thing.CREATURE, 1))
	hud.refresh()
	for control: Node in hud.find_children("*", "Control", true, false):
		assert_int((control as Control).get_focus_mode_with_override()).is_equal(Control.FOCUS_NONE)


func test_at_speed_16_the_panels_are_drawn_once_a_frame() -> void:
	var hud: Hud = _hud(WIDE, _record(200, true))
	hud.set_process(false)
	hud.source.clock.set_speed(16)
	hud.source.clock.play()
	hud._process(0.0)
	var before: int = hud.refreshes
	for turn: int in 10:
		hud.source.advance(0.05)
	hud._process(0.0)
	assert_int(hud.refreshes).is_equal(before + 1)
	hud._process(0.0)
	assert_int(hud.refreshes).is_equal(before + 1)


func _click(view: SubViewport, at: Vector2, button: MouseButton) -> void:
	for pressed: bool in [true, false]:
		var event: InputEventMouseButton = InputEventMouseButton.new()
		event.button_index = button
		event.position = at
		event.global_position = at
		event.pressed = pressed
		view.push_input(event)


func _buttons(heard: Heard) -> Array:
	return heard.events.filter(func(event: InputEvent) -> bool: return event is InputEventMouseButton)


## Creatures 1 and 2; creature 1 loses one hp a tick.
func _record(ticks: int, closed: bool) -> RunRecord:
	var full: Dictionary = {"hp": 10, "max_hp": 10, "level": 2, "gold": 5, "position": [1, 1]}
	var rows: Array = [Rows.key(0, {"1": full, "2": full})]
	for tick: int in range(1, ticks):
		rows.append(Rows.change(tick, {"1": {"hp": 10 - tick % 10}}))
	if closed:
		rows.append({"type": "footer", "t": ticks - 1})
	return Rows.record(rows)


func _hud(size: Vector2i, record: RunRecord, lists: HudLists = HudLists.read()) -> Hud:
	var view: SubViewport = auto_free(SubViewport.new())
	view.size = size
	add_child(view)
	var source: Source = Source.new(record)
	var hud: Hud = Hud.make(source, SharedState.new(source.clock), lists)
	view.add_child(hud)
	hud.sort_now()
	return hud


## Every text one can read on the opened thing.
func _texts(hud: Hud) -> Array[String]:
	var out: Array[String] = []
	for node: Node in hud.thing_panel.find_children("*", "", true, false):
		if (node is Label or node is Button) and (node as Control).is_visible_in_tree():
			out.append(str(node.get("text")))
	return out
