extends GdUnitTestSuite
## The action shown while playing and paused, and the one signal of a source. The action rows are invented:
## no record holds the field yet.

const Rows = preload("record_rows_for_tests.gd")
## One tick at the default 5 ticks a second.
const TICK: float = 0.2


func _action(name: String, since: int) -> Dictionary:
	return {"action": name, "target": 2, "since_tick": since, "until_tick": since + 2, "what": null}


## Body 1 harvests on ticks 1 and 2, does nothing on 3 to 7, strikes on 8, dies on 10.
func _source() -> Source:
	var rows: Array = [Rows.key(0, {"1": {"alive": true, "action": null}})]
	var changes: Dictionary = {1: {"action": _action("harvest", 1)}, 3: {"action": null},
		8: {"action": _action("blow", 8)}, 9: {"action": null}, 10: {"alive": false}}
	for tick: int in range(1, 13):
		rows.append(Rows.change(tick, {"1": changes[tick]} if changes.has(tick) else {}))
	return Source.new(Rows.record(rows))


func _shown(source: Source) -> Variant:
	return source.value(Thing.new(Thing.CREATURE, 1), "action_shown", source.clock.tick).data


func _play(source: Source, ticks: int) -> void:
	source.clock.play()
	for step: int in ticks:
		source.advance(TICK)


func test_a_finished_action_stays_for_half_a_second_and_ends() -> void:
	var source: Source = _source()
	_play(source, 2)
	assert_bool(_shown(source)["over"]).is_false()
	source.advance(TICK)
	assert_bool(_shown(source)["over"]).is_true()
	assert_str(_shown(source)["action"]["action"]).is_equal("harvest")
	source.advance(TICK)
	source.advance(TICK)
	assert_bool(_shown(source)["over"]).is_true()
	source.advance(TICK)
	assert_object(_shown(source)).is_null()


func test_with_the_setting_at_zero_nothing_stays() -> void:
	var source: Source = _source()
	source.action_shown.keep_seconds = 0.0
	_play(source, 3)
	assert_object(_shown(source)).is_null()


func test_paused_and_stepping_give_exactly_the_tick() -> void:
	var source: Source = _source()
	_play(source, 3)
	source.clock.pause()
	assert_object(_shown(source)).is_null()
	source.clock.step(-1)
	assert_bool(_shown(source)["over"]).is_false()
	source.clock.step(1)
	assert_object(_shown(source)).is_null()


func test_a_new_action_and_death_replace_the_finished_one() -> void:
	var source: Source = _source()
	source.action_shown.keep_seconds = 100.0
	_play(source, 7)
	assert_str(_shown(source)["action"]["action"]).is_equal("harvest")
	source.advance(TICK)
	assert_str(_shown(source)["action"]["action"]).is_equal("blow")
	source.advance(TICK)
	assert_bool(_shown(source)["over"]).is_true()
	source.advance(TICK)
	assert_object(_shown(source)).is_null()


func test_an_action_passed_over_in_one_long_frame_is_shown_as_over() -> void:
	var source: Source = _source()
	source.clock.play()
	source.advance(TICK * 5)
	assert_str(_shown(source)["action"]["action"]).is_equal("harvest")


func test_a_record_without_the_field_says_not_recorded() -> void:
	var source: Source = Source.new(Rows.record([Rows.key(0, {"1": {"alive": true}})]))
	assert_bool(source.value(Thing.new(Thing.CREATURE, 1), "action_shown", 0).is_known()).is_false()


func test_the_end_of_a_closed_record_tells_once_and_shows_the_exact_tick() -> void:
	var source: Source = Source.new(Rows.record([
		Rows.key(0, {"1": {"alive": true, "action": _action("harvest", 0)}}),
		Rows.change(1, {"1": {"action": null}}), Rows.change(2, {}), {"type": "footer", "t": 2}]))
	var told: Array = [0]
	source.picture_changed.connect(func() -> void: told[0] += 1)
	_play(source, 1)
	assert_bool(_shown(source)["over"]).is_true()
	source.advance(TICK)
	assert_int(told[0]).is_equal(2)
	assert_bool(source.clock.playing).is_false()
	assert_object(_shown(source)).is_null()


func test_the_source_tells_once_per_change_of_what_is_shown() -> void:
	var feed: RecordFeed = RecordFeed.new()
	feed.append(Rows.bytes([Rows.key(0, {"1": {"hp": 5}})]) + "\n".to_utf8_buffer())
	var source: Source = Source.new(feed.record)
	var told: Array = [0]
	source.picture_changed.connect(func() -> void: told[0] += 1)
	# Marks of the shown tick, two at once: told once.
	feed.append(_lines([Rows.mark(0, "comet", 1), Rows.mark(0, "comet", 1)], 2))
	assert_int(told[0]).is_equal(1)
	# Another tick: nothing.
	feed.append(_lines([Rows.change(1, {"1": {"hp": 4}})], 4))
	assert_int(told[0]).is_equal(1)
	source.clock.jump(1)
	assert_int(told[0]).is_equal(2)
	source.clock.jump(1)
	assert_int(told[0]).is_equal(2)


func _lines(rows: Array, first_seq: int) -> PackedByteArray:
	var out: PackedByteArray = []
	for index: int in rows.size():
		var row: Dictionary = (rows[index] as Dictionary).duplicate()
		row["seq"] = first_seq + index
		out.append_array((JSON.stringify(row) + "\n").to_utf8_buffer())
	return out
