class_name Deaths
extends RefCounted
## The deaths worked out from the death marks. A death lost in a gap with its mark is not among them.


## Deaths at or before `until`, earliest first.
static func of(record: RunRecord, until: int) -> Array[Death]:
	var out: Array[Death] = []
	for tick: int in record.mark_ticks():
		if tick > until:
			break
		for mark: Dictionary in record.marks_at(tick):
			if str(mark.get("kind")) == "death":
				out.append(death_of(record, tick, mark))
	return out


## The death one death mark of `tick` tells of.
static func death_of(record: RunRecord, tick: int, mark: Dictionary) -> Death:
	var death: Death = Death.new()
	death.tick = tick
	death.body = mark.get("body")
	death.cause = _field(mark, "cause")
	death.hazard = _field(mark, "hazard_kind")
	death.killer = _field(mark, "killer")
	death.place = BodyTrack.position_at(record, death.body, tick)
	return death


static func _field(mark: Dictionary, name: String) -> FactValue:
	return FactValue.known(mark[name]) if mark.has(name) else FactValue.not_recorded()
