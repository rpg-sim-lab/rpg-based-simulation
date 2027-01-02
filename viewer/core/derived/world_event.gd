class_name WorldEvent
extends RefCounted
## One thing that happened: kinds, ids, numbers and ticks, no text. `who` did it and it happened to `whom`; an
## event with one subject has it as `who`. Made by `Events`; not to be changed by who asks.

const BIRTH: String = "birth"
## A body that rose from the dead: `who` is the new body, `whom` the one it was.
const RISEN: String = "risen"
## A body that came in another way than birth or rising, or in a way the record does not name.
const ARRIVED: String = "arrived"
const FIGHT: String = "fight"
const LEVEL_UP: String = "level_up"
const DEATH: String = "death"
const PEOPLE_GONE: String = "people_gone"
## The order of events of one tick.
const KINDS: Array[String] = [BIRTH, RISEN, ARRIVED, FIGHT, LEVEL_UP, DEATH, PEOPLE_GONE]

## Made of kind, tick and bodies, so that a finished and a growing file give the same.
var id: String = ""
var kind: String = ""
## The tick it began, and the last tick something of it is known of.
var tick: int = 0
var known_to: int = 0
## A body id, of `people_gone` the people's id; null where the record names none.
var who: Variant = null
## False where the record does not say who.
var who_recorded: bool = true
## A body id or null.
var whom: Variant = null
## The bodies it is about, without repeats.
var bodies: Array[int] = []
## The body its place is the tile of, on `known_to`.
var placed_by: int = 0
## Of a death.
var cause: FactValue = null
## Of a fight, and of a death that ended one: [tick, attacker, victim, damage] of its blows.
var blows: Array[Array] = []
## attacker id -> damage dealt
var damage: Dictionary = {}
## Of a level change: the level reached.
var level: int = 0
## Of a fight: the tick of the death that ends it. Of a death: the id its fight had before.
var ended: int = -1
var fight_id: String = ""


static func make(event_kind: String, began: int, about: Array[int], of_id: Array[int] = []) -> WorldEvent:
	var out: WorldEvent = WorldEvent.new()
	out.kind = event_kind
	out.tick = began
	out.known_to = began
	out.bodies = about
	out.id = "%s/%d/%s" % [event_kind, began,
		"-".join((about if of_id.is_empty() else of_id).map(func(body: int) -> String: return str(body)))]
	return out


## Takes the blows of `from` up to `until`.
func take_blows(from: Array[Array], until: int) -> void:
	blows = []
	damage = {}
	for blow: Array in from:
		if blow[0] > until:
			break
		blows.append(blow)
		damage[blow[1]] = damage.get(blow[1], 0) + blow[3]
		known_to = maxi(known_to, blow[0])
		if kind == FIGHT:
			placed_by = blow[2]


## A fight as known at `until`.
func as_of(until: int) -> WorldEvent:
	var out: WorldEvent = WorldEvent.new()
	out.id = id
	out.kind = kind
	out.tick = tick
	out.known_to = tick
	out.who = who
	out.whom = whom
	out.bodies = bodies
	out.ended = ended
	out.take_blows(blows, until)
	return out
