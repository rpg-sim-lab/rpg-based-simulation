class_name FormValues
extends RefCounted
## What a form is given: values with their status. It never sees the source.

var value: FactValue = FactValue.not_recorded()
## The second value of a row that has `of`.
var of: FactValue = FactValue.not_recorded()
## The row of the list the form draws; set by the form itself.
var row: HudRows.Fact = null
## Thing -> the text that names it; asked only for the names a form draws.
var name_of: Callable = Callable()
## (thing, name) -> FactValue of that thing; asked only for what a list of rows draws.
var value_of: Callable = Callable()
## Thing -> the small picture in front of its name, or null.
var dot_of: Callable = Callable()
## The last tick of the time bar, where a line over time ends.
var until: int = 0
