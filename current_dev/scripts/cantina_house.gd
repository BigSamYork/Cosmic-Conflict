extends RefCounted
## Cast order is the contract and recorded voice order, not a save identifier.
const Voyager := preload("res://scripts/voyager_registry.gd")

const TITLES := {
	"": "The Last Orbit", "ignis": "The Ladle", "cryo": "Blue Hour",
	"vespera": "Night Line", "xylo": "The Reed Bed", "thalassa": "Lee Shore", "kharon": "Sun Dial"
}
const CAST := {
	"": Voyager.CONTACTS,
	"ignis": ["Ada Slag", "Flashpoint", "Kiln Ro", "Dr. Ember"],
	"cryo": ["Iris Rime", "Whiteout", "Pax Berg", "Dr. Neve"],
	"vespera": ["Juno Lux", "Crosswire", "Volt Hsu", "Dr. Lumen"],
	"xylo": ["Nia Reed", "Moth", "Moss Ivo", "Dr. Sorrel"],
	"thalassa": ["Ola Keel", "Undertow", "Tarn Pike", "Dr. Brine"],
	"kharon": ["Reva Sol", "Mirage", "Orr Flint", "Dr. Sirocco"]
}
const SEATING := {
	"": [0, 1, 2, 3], "ignis": [0, 2, 1, 3], "cryo": [3, 1, 0, 2],
	"vespera": [1, 3, 2, 0], "xylo": [2, 0, 3, 1], "thalassa": [3, 2, 1, 0], "kharon": [1, 0, 2, 3]
}

var story: String
var draw: int
var review := Voyager.review_id()
var android_slot := -1
var title: String
var names: Array
var seating: Array
var counter: Texture2D
var room: Texture2D
var jackets: Texture2D
var profiles: Texture2D
var speech: Texture2D

func _init(sector := "", seating_draw := 0) -> void:
	story = sector
	draw = seating_draw
	title = TITLES[story]
	names = CAST[story].duplicate()
	seating = SEATING[story].duplicate()
	if not story.is_empty():
		android_slot = draw % 5 - 1
		if android_slot >= 0:
			names[android_slot] = "Ilex-7"
		var order := draw / 5
		for i in range(3, 0, -1):
			var other := (i + order) % (i + 1)
			var swap: int = seating[i]
			seating[i] = seating[other]
			seating[other] = swap
			order /= i + 1
	if story.is_empty():
		counter = preload("res://assets/frontier/cantina.png")
		room = preload("res://assets/frontier/last_orbit.png")
		jackets = preload("res://assets/frontier/uniforms.png")
		profiles = preload("res://assets/frontier/profiles.png")
		speech = preload("res://assets/frontier/cantina_dialogue.png")
	else:
		# Keep just the docked world's plates resident, shared across all four rigs.
		var path := "res://assets/frontier/%s/" % story
		counter = load(path + "cast.webp")
		room = load(path + "room.webp")
		jackets = load(path + "jackets.webp")
		profiles = load(path + "side.webp")
		speech = load(path + "speech.webp")

func traveller(role: int) -> int:
	return Voyager.ASTRA[role] if story.is_empty() else 0

func voice_bank(role: int) -> String:
	return "ilex" if role == android_slot else story
