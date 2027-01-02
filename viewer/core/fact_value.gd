class_name FactValue
extends RefCounted
## A value with its status, so that what is not recorded is never shown as empty, 0 or false.

enum Status { KNOWN, NOT_RECORDED }

var status: Status = Status.NOT_RECORDED
## What the record says; null when not recorded, and also when the record says null.
var data: Variant = null
## For a value counted over a day: the tick it counts after, when the record is shorter than a day; else null.
var since: Variant = null


static func known(value: Variant) -> FactValue:
	var out: FactValue = FactValue.new()
	out.status = Status.KNOWN
	out.data = value
	return out


static func not_recorded() -> FactValue:
	return FactValue.new()


func is_known() -> bool:
	return status == Status.KNOWN


## The one way to a number: always a float, so that a share such as hp of max_hp is not cut to 0.
## NAN when the value is not a known number.
func number() -> float:
	if data is int or data is float:
		return float(data)
	return NAN
