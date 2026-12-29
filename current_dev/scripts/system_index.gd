extends OptionButton
## A searchable list of chart contacts, shared by navigation and the exchange.
## Uncharted signals are searchable by chart number, never by their hidden names.
signal chosen(id: int)
const Atlas := preload("res://scripts/star_atlas.gd")
const Voyage := preload("res://scripts/star_voyage.gd")
var field: LineEdit
var labels := {}
var terms := {}
var current := -1
var unknown := ""

func setup(row: Control, v: Voyage, id: int, chart := false, cleared: Array = []) -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	custom_minimum_size.y = 42
	fit_to_longest_item = false
	allow_reselect = true
	var contacts := {}
	for key in v.visited + v.hints:
		contacts[key] = true
	for key in Atlas.nearby(v.system_id, v.jump_range()):
		contacts.get_or_add(key, false)
	# The chart can also pick a single anonymous signal beyond drive range.
	if id >= 0:
		contacts.get_or_add(id, false)
	if not chart:
		contacts.erase(v.system_id)
	var ids := contacts.keys()
	var origin := Atlas.position_of(v.system_id)
	var distances := {}
	for key in ids:
		distances[key] = origin.distance_to(Atlas.position_of(key))
	ids.sort_custom(func(a: int, b: int) -> bool: return distances[a] < distances[b])
	for key in ids:
		var title := Atlas.name_for(key) if contacts[key] else "Uncharted %04d" % key
		var text_for_search := "%s %04d" % [title, key]
		var note := ""
		if chart and contacts[key] and key in Atlas.RESCUES and Atlas.RESCUES[key] not in cleared:
			note = "   ·   Rescue"
		elif not chart and (not contacts[key] or not v.briefed(key)):
			note = "   ·   Avg."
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
