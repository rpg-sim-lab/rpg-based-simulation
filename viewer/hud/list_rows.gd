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


class Event:
	var name: String = ""
	var picture: String = ""
	var sentence: String = ""
	var weight: String = ""
	var links: Array[String] = []


## Which panel sits where, in a wide and in a narrow window. The row `window` holds the limit between them.
class Place:
	var name: String = ""
	## The part of the screen: left, right, top or bottom.
	var wide: String = ""
	var narrow: String = ""
	## A panel of one figure: the kind of the thing and the name of the fact.
	var kind: String = ""
	var fact: String = ""
	## A window narrower than this is narrow.
	var narrow_under: int = 0
