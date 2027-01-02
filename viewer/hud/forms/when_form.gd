extends HudForm
## A moment as day and tick, in the words the time bar uses. Data that is no moment is shown as its word.


func _show_known(values: FormValues, words: HudWords) -> void:
	var at: DayTick = values.value.data as DayTick
	($Shown as Label).text = words.text(str(values.value.data)) if at == null \
		else words.text("day_tick").format({"day": at.day, "tick": at.tick})
