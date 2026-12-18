extends OptionButton
## A searchable list of chart contacts, shared by navigation and the exchange.
## The caller supplies the known systems so searching cannot reveal a new one.
signal chosen(id: int)
const Atlas := preload("res://scripts/star_atlas.gd")
var field: LineEdit
var labels := {}
var terms := {}
var current := -1
var unknown := ""

func setup(row: Control, ids: Array[int], distances: Dictionary, id: int, rescues := false, cleared: Array = []) -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	custom_minimum_size.y = 42
	fit_to_longest_item = false
	for key in ids:
		var title := Atlas.name_for(key)
		var text_for_search := "%s %04d" % [title, key]
		var note := ""
		if rescues and key in Atlas.RESCUES:
			var sector: String = Atlas.RESCUES[key]
			var planet := SectorCatalog.name_for(sector)
			text_for_search += " " + planet
			if sector not in cleared:
				note = "   ·   Rescue"
		terms[key] = text_for_search.to_lower()
		labels[key] = "%s    /    %.1f ly%s" % [title, distances[key], note]
	if ids.size() > 9:
		field = LineEdit.new()
		field.name = "FindSystem"
		field.placeholder_text = "Find system"
		field.clear_button_enabled = true
		field.max_length = 44
		field.custom_minimum_size.x = 196
		field.text_changed.connect(_filter)
		field.text_submitted.connect(_submit)
		row.add_child(field)
	row.add_child(self)
	item_selected.connect(_choose)
	current = id
	_filter("")

func _filter(value: String) -> void:
	var term := value.strip_edges().to_lower()
	clear()
	for id: int in labels:
		if term.is_empty() or term in terms[id]:
			add_item(labels[id], id)
	disabled = item_count == 0
	select(-1)
	if term.is_empty():
		_display()
	else:
		text = "No matches" if disabled else "%d found   /   %s" % [item_count, get_item_text(0)]

func _submit(_value: String) -> void:
	if item_count:
		_choose(0)

func _choose(index: int) -> void:
	var id := get_item_id(index)
	if field:
		field.release_focus()
	chosen.emit(id)

func show_contact(id: int, fallback := "") -> void:
	current = id
	unknown = fallback
	if field and not field.text.is_empty():
		field.text = ""
		_filter("")
	else:
		_display()

func _display() -> void:
	select(get_item_index(current))
	if selected < 0:
		text = unknown if not unknown.is_empty() else "No field reports"
