class_name Fight
extends RefCounted
## The blows of one unordered pair, as long as no quiet stretch or gap parts them.

## The two bodies, lower id first.
var pair: Array[int] = []
var first: int = 0
var last: int = 0
var hits: int = 0
## attacker id -> damage dealt in this fight
var damage: Dictionary = {}
## [tick, attacker, victim, damage] of each blow, in order.
var blows: Array[Array] = []
## A gap starts before the fight could be seen to end.
var cut_by_gap: bool = false


func dealt_by(id: int) -> Variant:
	return damage.get(id, 0)


func other(id: int) -> int:
	return pair[0] if pair[1] == id else pair[1]
