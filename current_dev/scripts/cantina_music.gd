extends RefCounted
## The Last Orbit keeps one set running across the counter and both shifts.
## No game random numbers, save data or decoded samples live in the set list.
const TITLES := [
	"Three Moons Late", "Freight Elevator", "Two Tickets to Caph",
	"Nine Knives Draws", "The Long Eclipse", "Sixth Ring Waltz",
	"Blue Shift Shuffle", "Red Line Express", "Soft Landing",
	"Signal on Seven", "Sunward Ferry", "Night Watch"
]
const FOLDER := "res://assets/music/cantina/"
const PHRASES := 10
const RECENT := 5
var rng := RandomNumberGenerator.new()
var remaining: Array[String] = []
var recent: Array[String] = []
var arrangements: Dictionary = {}
var title := ""
var pattern := 0
var rate := 1.
var offset := 0.
var length := 0.

func _init(seed_value := -1) -> void:
	if seed_value < 0:
		rng.randomize()
	else:
		rng.seed = seed_value

func next_number() -> void:
	# All twelve numbers play before the set repeats. Don't repeat a tune
	# just because the old set has ended and a new one is starting.
	if remaining.is_empty():
		remaining.assign(TITLES)
	var choices := remaining.filter(func(track: String) -> bool: return not recent.has(track))
	title = choices[rng.randi_range(0, choices.size() - 1)]
	remaining.erase(title)
	recent.append(title)
	if recent.size() > RECENT:
		recent.pop_front()
	# An odd stride visits every ten-bit assignment of eight-bar phrases
	# before returning to the first. The two players trade fours inside it.
	pattern = int(arrangements.get(title, rng.randi())) & 1023
	arrangements[title] = (pattern + 613) & 1023
	rate = pow(2., rng.randi_range(-1, 1) / 12.)
	offset = 0.

func solo(half: int) -> int:
	var phrase := clampi(half / 2, 0, PHRASES - 1)
	var lead := (pattern >> phrase) & 1
	# Give the rhythm section four bars in the breakdown.
	if half == 8:
		return 0
	if half % 2 and phrase in [1, 2, 3, 5, 6, 7, 8]:
		lead = 1 - lead
	return 1 + lead

func performance() -> AudioStreamSynchronized:
	var band := AudioStreamSynchronized.new()
	band.stream_count = 3
	for i in 3:
		var stem := load("%s%s %d.ogg" % [FOLDER, title, i]) as AudioStreamOggVorbis
		if not stem or stem.loop:
			return null
		if i == 0:
			length = stem.get_length()
		if absf(stem.get_length() - length) > 0.002:
			return null
		band.set_sync_stream(i, stem)
	mix(band, offset)
	return band

func mix(band: AudioStreamSynchronized, time: float) -> void:
	offset = time
	var section := length / (PHRASES * 2)
	var half := floori(time / section)
	var at := fposmod(time, section)
	var lead := solo(half)
	var next := solo(half + 1)
	# Exchange instruments in the breath before a downbeat. The entire
	# rhythm section and its room tail run through this change uninterrupted.
	var blend := smoothstep(section - 0.18, section - 0.018, at)
	for i in [1, 2]:
		var gain := lerpf(float(lead == i), float(next == i), blend)
		var db := linear_to_db(maxf(.0001, gain))
		if not is_equal_approx(band.get_sync_stream_volume(i), db):
			band.set_sync_stream_volume(i, db)
