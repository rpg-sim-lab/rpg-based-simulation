class_name FormValues
extends RefCounted
## What a form is given: values with their status. It never sees the source.

var value: FactValue = FactValue.not_recorded()
## The second value of a row that has `of`.
var of: FactValue = FactValue.not_recorded()
## Thing -> the text that names it; asked only for the names a form draws.
var name_of: Callable = Callable()
