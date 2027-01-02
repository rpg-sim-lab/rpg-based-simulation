extends GdUnitTestSuite
## The clock: real time goes in, ticks come out, and it never passes the recorded ends.

const Rows = preload("record_rows_for_tests.gd")

var _told: Array = []


## A record of ticks 10 to 14, closed unless said otherwise.
func _clock(closed: bool = true) -> PlayClock:
	var rows: Array = [Rows.key(10, {})]
	for tick: int in range(11, 15):
		rows.append(Rows.change(tick, {}))
	if closed:
		rows.append({"type": "footer", "t": 14})
	var clock: PlayClock = PlayClock.new(Rows.record(rows))
	clock.ticks_per_second = 4.0
	_told = []
	clock.tick_changed.connect(func(tick: int) -> void: _told.append(tick))
	return clock


func test_half_a_tick_moves_nothing_and_the_rest_is_kept() -> void:
	var clock: PlayClock = _clock()
	clock.play()
	clock.advance(0.125)
	assert_int(clock.tick).is_equal(10)
	clock.advance(0.125)
	assert_int(clock.tick).is_equal(11)
	assert_array(_told).is_equal([11])


func test_the_part_of_the_tick_is_0_paused_1_after_a_jump_and_else_what_has_passed() -> void:
	var clock: PlayClock = _clock(false)
	assert_float(clock.part()).is_equal(0.0)
	clock.play()
	assert_float(clock.part()).is_equal(1.0)
	clock.advance(0.375)
	assert_float(clock.part()).is_equal(0.5)
	clock.jump(12)
	assert_float(clock.part()).is_equal(1.0)
	# A growing record that has no more to show rests on its last tick.
	clock.advance(10.0)
	clock.advance(0.125)
	assert_float(clock.part()).is_equal(1.0)


func test_a_paused_clock_does_not_move() -> void:
	var clock: PlayClock = _clock()
	clock.advance(10.0)
	assert_int(clock.tick).is_equal(10)
	assert_array(_told).is_empty()


func test_a_speed_change_keeps_the_tick_and_only_listed_speeds_are_taken() -> void:
	var clock: PlayClock = _clock()
	clock.jump(11)
	clock.set_speed(2)
	clock.set_speed(3)
	assert_int(clock.speed).is_equal(2)
	assert_int(clock.tick).is_equal(11)
	clock.play()
	clock.advance(0.25)
	assert_int(clock.tick).is_equal(13)


func test_steps_and_jumps_stop_at_the_ends() -> void:
	var clock: PlayClock = _clock()
	clock.play()
	clock.step(-1)
	assert_bool(clock.playing).is_false()
	assert_int(clock.tick).is_equal(10)
	clock.jump(99)
	assert_int(clock.tick).is_equal(14)
	clock.step(1)
	assert_int(clock.tick).is_equal(14)
	clock.jump(-5)
	assert_int(clock.tick).is_equal(10)
	assert_array(_told).is_equal([14, 10])


func test_a_long_frame_does_not_pass_the_end_and_a_closed_record_pauses_there() -> void:
	var clock: PlayClock = _clock()
	clock.play()
	clock.advance(100.0)
	assert_int(clock.tick).is_equal(14)
	assert_bool(clock.playing).is_false()
	clock.play()
	assert_bool(clock.playing).is_false()


func test_a_growing_record_waits_at_now_and_goes_on_when_rows_arrive() -> void:
	var feed: RecordFeed = RecordFeed.new()
	feed.append(Rows.bytes([Rows.key(10, {}), Rows.change(11, {})]) + "\n".to_utf8_buffer())
	var clock: PlayClock = PlayClock.new(feed.record)
	clock.ticks_per_second = 4.0
	clock.play()
	clock.advance(100.0)
	assert_int(clock.tick).is_equal(11)
	assert_bool(clock.playing).is_true()
	var more: Dictionary = Rows.change(12, {})
	more["seq"] = 3
	feed.append((JSON.stringify(more) + "\n").to_utf8_buffer())
	assert_int(clock.now()).is_equal(12)
	# The time spent waiting is not made up for.
	clock.advance(0.125)
	assert_int(clock.tick).is_equal(11)
	clock.advance(0.125)
	assert_int(clock.tick).is_equal(12)


func test_a_jump_into_a_gap_stays_on_that_tick() -> void:
	var source: Source = Source.new(RecordReader.read_file(Rows.fixture_path("hole.jsonl")).record)
	source.clock.jump(26)
	assert_int(source.clock.tick).is_equal(26)
	assert_bool(source.picture().is_gap).is_true()
