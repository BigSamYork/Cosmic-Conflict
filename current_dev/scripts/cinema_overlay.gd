extends CanvasLayer

# A few recordings pause inside a sentence. Store only the last words of
# those phrases, never a second copy of a voice script.
const PAUSES := {
	"school": ["diagnostic pulse", "Captain."],
	"clearance": ["frequency.", "vector—that cruiser"],
	"confession": ["acoustic signature", "scratch.", "personal clearance", "yesterday."],
	"answer": ["blackout."],
	"home": ["sharp."],
	"dawn_home": ["person.", "broken,"],
}

static func recorded_phrases(line: String, cue: String) -> PackedStringArray:
	var result := PackedStringArray()
	var start := 0
	for phrase: String in PAUSES[cue]:
		var end := line.find(phrase + " ", start)
		if end < 0:
			return PackedStringArray()
		end += phrase.length()
		result.append(line.substr(start, end - start))
		start = end + 1
	result.append(line.substr(start))
	for page in result:
		if page.length() > 84 or page.is_empty():
			return PackedStringArray()
	return result

# Balance the pages of a transmission together. Prefer full sentences and
# natural pauses, keep the final phrase with its object and preserve the
# recording's elapsed-time markers even when break points move.
static func portions(line: String, cue := "") -> PackedStringArray:
	if PAUSES.has(cue):
		var recorded := recorded_phrases(line, cue)
		if not recorded.is_empty():
			return recorded
	var words := line.split(" ", false)
	var n := words.size()
	var next := PackedInt32Array()
	next.resize(n)
	var cost := PackedFloat32Array()
	cost.resize(n + 1)
	for i in range(n - 1, -1, -1):
		cost[i] = INF
		var length := -1
		for j in range(i, n):
			length += 1 + words[j].length()
			if length > 84 and j > i:
				break
			var score := 0.58 + pow(absf(length - 56.0) / 36.0, 2.0)
			if length < 20:
				score += 3.0
			if j < n - 1:
				var stop := words[j].right(1)
				if stop in [".", "!", "?"]:
					score -= 0.72
				elif stop == ",":
					score -= 0.26
				elif words[j].to_lower() in ["a", "the", "on", "to", "of", "in", "an", "and", "that", "your", "my", "at"] or words[j].ends_with("’s") or words[j].ends_with("'s"):
					score += 2.9
				else:
					score += 0.37
			score += cost[j + 1]
			if score < cost[i]:
				cost[i] = score
				next[i] = j + 1
	var result := PackedStringArray()
	var start := 0
	while start < n:
		result.append(" ".join(words.slice(start, next[start])))
		start = next[start]
	return result

static func cue_times(parts: PackedStringArray, length: int, seconds: float) -> PackedFloat32Array:
	var offsets := PackedFloat32Array()
	var consumed := 0
	for part in parts:
		offsets.append(consumed * seconds / float(maxi(1, length)))
		consumed += part.length() + 1
	return offsets

func _ready() -> void:
	for label: Label in [$Location, $Speaker, $Title]:
		var font := FontVariation.new()
		font.base_font = label.get_theme_font("font")
		font.spacing_glyph = 2 if label != $Title else 1
		font.variation_embolden = 0.27
		label.add_theme_font_override("font", font)
	get_viewport().size_changed.connect(_fit)
	_fit()

func _fit() -> void:
	var area := get_viewport().get_visible_rect().size
	var scale := clampf(minf(area.x / 1920.0, area.y / 1080.0), 0.6, 1.3)
	for spec in [[$Title, 62], [$Location, 23], [$Speaker, 24], [$Caption, 40], [$Skip, 23]]:
		spec[0].add_theme_font_size_override("font_size", roundi(spec[1] * scale))
	$Skip.offset_left = -215 * scale
	$Skip.offset_bottom = 53 * scale
	write($Caption.text)

func write(text: String) -> void:
	var caption: Label = $Caption
	var area := get_viewport().get_visible_rect().size
	var width := area.x * 0.814
	var font := caption.get_theme_font("font")
	var size := caption.get_theme_font_size("font_size")
	# If the caption needs two lines, shrink the label until both rows are
	# close to the same width. The underlying text stays verbatim.
	var row := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var words := text.split(" ", false)
	var span := width
	if row > width * 0.86:
		for i in range(1, words.size()):
			var left := font.get_string_size(" ".join(words.slice(0, i)), HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
			var right := font.get_string_size(" ".join(words.slice(i)), HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
			span = minf(span, maxf(left, right) + size * 0.52)
	caption.anchor_right = caption.anchor_left + span / maxf(1.0, area.x)
	caption.text = text
	# The label rounds word boundaries and bears trailing spaces differently
	# from the font measurement. Check the shaped result before displaying it.
	while span < width and caption.get_line_count() > 2:
		span = minf(width, span + size * 0.5)
		caption.anchor_right = caption.anchor_left + span / maxf(1.0, area.x)
