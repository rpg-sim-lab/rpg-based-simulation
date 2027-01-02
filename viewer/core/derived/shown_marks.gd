class_name ShownMarks
extends RefCounted
## Which fight and death marks show at a tick, from the record's `fight` and `death` rows only. A fight mark stands
## from the last blow of its pair, at the victim's tile on the blow's tick; a death mark at the dead body's tile on
## its tick. At speed a mark stands more ticks, so that it stands a least time (`least_ticks`). A gap shows
## nothing and no mark of before it is shown after it. The answer depends on the record, the tick and that number
## alone, so that jumping gives what playing gives. Only as many ticks as the longest mark stands are looked
## through.

const FIGHT: String = "fight"
const DEATH: String = "death"

var _record: RunRecord = null
var _fight_ticks: int = 0
var _death_ticks: int = 0
## Vector2i(body, tick) -> its tile there; only known ones.
var _tiles: Dictionary = {}


func _init(record: RunRecord, fight_ticks: int, death_ticks: int) -> void:
	_record = record
	_fight_ticks = fight_ticks
	_death_ticks = death_ticks


## The ticks that pass in `seconds` of playing at this speed, rounded up.
static func least_ticks(seconds: float, ticks_per_second: float, speed: int) -> int:
	return ceili(seconds * ticks_per_second * speed - 0.000001)


## [{kind, tile, tick}], one for a tile: a death before a fight, else the later one. No mark stands for fewer
## than `least` ticks.
func at(tick: int, least: int = 0) -> Array[Dictionary]:
	var by_tile: Dictionary = {}
	## Vector2i pair -> the tick of its last blow.
	var struck: Dictionary = {}
	var fight_ticks: int = maxi(_fight_ticks, least)
	var death_ticks: int = maxi(_death_ticks, least)
	for ago: int in maxi(fight_ticks, death_ticks):
		var then: int = tick - ago
		if not _record.is_recorded(then):
			break
		for mark: Dictionary in _record.marks_at(then):
			match str(mark.get("kind")):
				DEATH:
					if ago < death_ticks:
						_put(by_tile, DEATH, mark.get("body"), then)
				FIGHT:
					if ago >= fight_ticks:
						continue
					var attacker: int = mark.get("attacker")
					var victim: int = mark.get("victim")
					var pair: Vector2i = Vector2i(mini(attacker, victim), maxi(attacker, victim))
					# Both may strike on one tick: then each is a victim there.
					if struck.get_or_add(pair, then) == then:
						_put(by_tile, FIGHT, victim, then)
	var out: Array[Dictionary] = []
	out.assign(by_tile.values())
	return out


## Called from the latest tick to the earliest.
func _put(by_tile: Dictionary, kind: String, body: int, tick: int) -> void:
	var key: Vector2i = Vector2i(body, tick)
	if not _tiles.has(key):
		var position: FactValue = BodyTrack.position_at(_record, body, tick)
		if not (position.is_known() and position.data is Array):
			return
		_tiles[key] = Vector2i(int(position.data[0]), int(position.data[1]))
	var tile: Vector2i = _tiles[key]
	if not by_tile.has(tile) or (kind == DEATH and by_tile[tile]["kind"] == FIGHT):
		by_tile[tile] = {"kind": kind, "tile": tile, "tick": tick}
