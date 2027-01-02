class_name HudRows
extends RefCounted
## One typed row of each HUD list (hud/lists/*.json). The lists say WHAT is shown.


## A kind of thing that can be opened.
class Kind:
	var name: String = ""
	var picture: String = ""
	var pages: Array[String] = []
	## The value asked of the source for the name of one thing of this kind.
	var title_value: String = ""
	## What the head of the opened thing offers, of `HudLists.MOVES`.
	var moves: Array[String] = []


class Page:
	var name: String = ""
	## A key of the words list.
	var title: String = ""
	var picture: String = ""
	var facts: Array[String] = []


class Fact:
	var name: String = ""
	## The name asked of the source.
	var value: String = ""
	var form: String = ""
	## A second value, for a bar's full length.
	var of: String = ""
	## Keys of the words list: the word in front of the value, and the sentence for mouse-over.
	var word: String = ""
	var sentence: String = ""
	var picture: String = ""
	## "missing" (not recorded), "null" (known to be empty) or "never".
	var leave_out: String = "never"
	## Word and sentence of a value that counts from a tick and not over a whole day; {tick} is that tick.
	var word_since: String = ""
	var sentence_since: String = ""
	## A key of the words list: the words of one comparison bar; a {name} in them is a value of the bar's entry.
	var label: String = ""
	## Values asked of each thing of a list of rows; a part with no name is not drawn.
	var row_number: String = ""
	var row_change: String = ""
	var row_line: String = ""
	var row_faint: String = ""


## How one kind of event is told.
class Event:
	var name: String = ""
	var picture: String = ""
	## Keys of the words list; a {name} in the text is a value of the event. `sentence_alone` is told when one of
	## them is missing, as when nobody did it.
	var sentence: String = ""
	var sentence_alone: String = ""
	## The weight of the kind, raised from small to normal when one of its bodies is of a normal kind.
	var weight: String = ""
	var normal_kinds: Array[String] = []
	## An event of this kind and of normal weight is marked on the time bar; a big one always is.
	var on_time_bar: bool = false
	## A key of the words list: what the mouse over this kind's mark at the map's edge says; {when} is its moment.
	var over: String = ""


## Which panel sits where, in a wide and in a narrow window. The row `window` holds the limit between them.
class Place:
	var name: String = ""
	## The part of the screen: left, right, top or bottom.
	var wide: String = ""
	var narrow: String = ""
	## Its part of the height of a column it shares in a narrow window; 0 for an equal one.
	var narrow_share: int = 0
	## A panel of one figure: the kind of the thing and the name of the fact.
	var kind: String = ""
	var fact: String = ""
	## The page a press on the figure opens.
	var page: String = ""
	## The switch of the map whose being on shows a sign beside the figure, with its word and mouse-over.
	var sign_of: String = ""
	var sign_word: String = ""
	var sign_over: String = ""
	## A window narrower than this is narrow.
	var narrow_under: int = 0
