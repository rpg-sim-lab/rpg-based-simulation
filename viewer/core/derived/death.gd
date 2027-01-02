class_name Death
extends RefCounted
## One death mark: who, when, and what the record says of the how. Each but `tick` and `body` has a status.

var tick: int = 0
var body: int = 0
var cause: FactValue = null
var hazard: FactValue = null
## Known null: the record says no one.
var killer: FactValue = null
var place: FactValue = null
