extends GdUnitTestSuite
## One walk over many ticks gives what a plain rebuild from the key gives: the pictures, the one of the tick
## before, and the finished actions. What was given out never changes.

const Rows = preload("record_rows_for_tests.gd")


## Made-up ticks 0 to 59, a key every 10; ticks 23 to 25 are lost. Bodies act, stop, die, come back and go.
func _busy_record() -> RunRecord:
	var random: RandomNumberGenerator = RandomNumberGenerator.new()
	random.seed = 7
	var rows: Array = []
	for tick: int in 60:
		if tick >= 23 and tick <= 25:
			continue
		var bodies: Dictionary = {}
		for id: int in 6:
			if tick % 10 != 0 and random.randf() > 0.5:
				continue
			var fields: Dictionary = {"hp": random.randi_range(0, 9)}
			var chance: float = random.randf()
			if chance < 0.35:
				fields["action"] = "act%d" % random.randi_range(0, 3)
			elif chance < 0.7:
				fields["action"] = null
			if random.randf() < 0.08:
				fields["alive"] = false
			elif tick % 10 == 0:
				fields["alive"] = true
			bodies[str(id)] = fields
		rows.append(Rows.key(tick, bodies) if tick % 10 == 0 else Rows.change(tick, bodies))
		if random.randf() < 0.1:
			rows.append(Rows.mark(tick, "gone", random.randi_range(0, 5)))
	return Rows.record(rows)


## The plain way: from the key, a new table for every tick.
static func _plain(record: RunRecord, tick: int) -> Dictionary:
	var bodies: Dictionary = {}
	if not record.is_recorded(tick):
		return bodies
	for at: int in range(record.key_tick_for(tick), tick + 1):
		var rows: Dictionary = record.rows_at(at)
		var out: Dictionary = {}
		if record.is_key(at):
			out = rows.duplicate(true)
		else:
			for id: int in bodies:
				if not PictureBuilder.is_dead(bodies[id]):
					out[id] = bodies[id]
			for id: int in rows:
				var fields: Dictionary = (out.get(id, {}) as Dictionary).duplicate()
				fields.merge(rows[id], true)
				out[id] = fields
		for mark: Dictionary in record.marks_at(at):
			if mark.get("kind") == "gone":
				out.erase(mark.get("body"))
		bodies = out
	return bodies


func test_steps_and_jumps_give_the_plain_picture_and_earlier_pictures_stay() -> void:
	var record: RunRecord = _busy_record()
	var builder: PictureBuilder = PictureBuilder.new(record)
	var given: Array = []
	var ticks: Array = [0, 1, 2, 3, 9, 10, 11, 15, 22, 24, 30, 31, 45, 12, 13, 59, 0, 40, 39, 41]
	for tick: int in range(0, 60, 4):
		ticks.append(tick)
	for tick: int in ticks:
		var got: WorldPicture = builder.picture(tick)
		assert_dict(got.bodies()).is_equal(_plain(record, tick))
		given.append([got, got.bodies().duplicate(true)])
		var before: WorldPicture = builder.kept(tick - 1)
		if before != null:
			assert_dict(before.bodies()).is_equal(_plain(record, tick - 1))
			given.append([before, before.bodies().duplicate(true)])
	for pair: Array in given:
		assert_dict((pair[0] as WorldPicture).bodies()).is_equal(pair[1])


func test_the_tick_before_is_kept_when_stepping_also_onto_a_key() -> void:
	var builder: PictureBuilder = PictureBuilder.new(_busy_record())
	builder.picture(8)
	for tick: int in range(9, 13):
		builder.picture(tick)
		assert_object(builder.kept(tick - 1)).is_not_null()
	assert_int(builder.steps).is_equal(1)


func test_following_gives_the_finished_actions_of_the_full_way() -> void:
	var record: RunRecord = _busy_record()
	for from: int in range(0, 59, 3):
		for to: int in [from + 1, from + 4, from + 13]:
			if to > 59:
				continue
			var builder: PictureBuilder = PictureBuilder.new(record)
			var followed: ActionShown = ActionShown.new()
			builder.picture(from)
			var got: WorldPicture = builder.follow(from, to, ActionShown.FIELD, followed.follow)
			assert_dict(got.bodies()).is_equal(_plain(record, to))
			assert_dict(followed._over).is_equal(_full_way(record, from, to, followed.keep_seconds))


## The finished actions when every body of every tick after `from` is looked at.
func _full_way(record: RunRecord, from: int, to: int, keep: float) -> Dictionary:
	var over: Dictionary = {}
	var before: Dictionary = _plain(record, from)
	for at: int in range(from + 1, to + 1):
		var after: Dictionary = _plain(record, at)
		if not record.is_recorded(at):
			over.clear()
		else:
			for id: int in over.keys():
				if not after.has(id):
					over.erase(id)
			for id: int in after:
				var was: Variant = (before.get(id, {}) as Dictionary).get(ActionShown.FIELD)
				if PictureBuilder.is_dead(after[id]) or after[id].get(ActionShown.FIELD) != null:
					over.erase(id)
				elif was != null:
					over[id] = [was, keep]
		before = after
	return over
