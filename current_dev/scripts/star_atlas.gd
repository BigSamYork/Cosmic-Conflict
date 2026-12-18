extends RefCounted
## A cell address is the only permanent identifier. The integer mixer, coordinates
## and table order are part of the save format. Never roll the global RNG here.

const WIDTH := 32
const LAYERS := 4
const PLANE := WIDTH * WIDTH
const COUNT := PLANE * LAYERS
const HOME := 2576
const SOL := HOME - WIDTH * 4 + 2
const ACHENAR := HOME + WIDTH * 4 - 2
const PITCH := 3.4
const RANGES := [5.4, 9.2, 13.0, 16.8]
const RIFTS := [3, 6, 9]
const GAPS := [4.0, 7.9, 11.6]
const RESCUES := {
	HOME + 1: "ignis", HOME - 2 * WIDTH - 1: "cryo", HOME + 3 * WIDTH + 3 - PLANE: "vespera",
	HOME + 5 * WIDTH - 5: "xylo", HOME - 6 * WIDTH + 7 + PLANE: "thalassa", HOME - 8 * WIDTH - 9 - PLANE: "kharon"
}
const BEACONS := {
	SOL: "Sol", ACHENAR: "Achenar",
	HOME: "Astra", HOME + 1: "Aldebaran", HOME - 1: "Caph", HOME - WIDTH: "Altair",
	HOME + WIDTH: "Menkar", HOME - PLANE: "Mizar", HOME + PLANE: "Alcor",
	HOME - 2 * WIDTH - 1: "Alhena", HOME + 3 * WIDTH + 3 - PLANE: "Rigel",
	HOME + 5 * WIDTH - 5: "Antares", HOME - 6 * WIDTH + 7 + PLANE: "Fomalhaut",
	HOME - 8 * WIDTH - 9 - PLANE: "Arcturus"
}
const BAYER := ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta",
	"Iota", "Kappa", "Lambda", "Mu", "Nu", "Xi", "Omicron", "Pi", "Rho", "Sigma", "Tau",
	"Upsilon", "Phi", "Chi", "Psi", "Omega"]
const CONSTELLATIONS := [
	"Andromedae", "Antliae", "Apodis", "Aquarii", "Aquilae", "Arae", "Arietis", "Aurigae",
	"Bootis", "Caeli", "Camelopardalis", "Cancri", "Capricorni", "Carinae", "Cassiopeiae", "Centauri",
	"Cephei", "Ceti", "Chamaeleontis", "Circini", "Columbae", "Corvi", "Crateris", "Crucis",
	"Cygni", "Delphini", "Doradus", "Draconis", "Equulei", "Eridani", "Fornacis", "Geminorum",
	"Gruis", "Herculis", "Horologii", "Hydrae", "Indi", "Lacertae", "Leonis", "Leporis",
	"Librae", "Lupi", "Lyncis", "Lyrae", "Mensae", "Muscae", "Normae", "Octantis",
	"Ophiuchi", "Orionis", "Pavonis", "Pegasi", "Persei", "Phoenicis", "Pictoris", "Piscium",
	"Reticuli", "Sagittae", "Scorpii", "Serpentis", "Tauri", "Velorum", "Virginis", "Volantis"
]
const FACTIONS := ["Astra Union", "Vanguard Command", "Free Captains", "The Hive", "Neutral"]
const FLAGS := [Color("#68dfd9"), Color("#93b7ff"), Color("#f0b975"), Color("#cb9cec"), Color("#a9b6c1")]
const NEUTRAL := 4
const BRIEFED := [HOME, HOME + 1, HOME - 1, HOME - WIDTH]
const STARS := ["M", "K", "G", "F", "A", "B"]
const SPECTRUM := [Color("#ff936d"), Color("#ffbf82"), Color("#ffdc98"), Color("#fff1cd"), Color("#c0e4ff"), Color("#8eb6ff")]
const BIOMES := ["basalt", "ice", "mesa", "lagoon", "steppe", "dusk"]
const WORLDS := ["Basalt flats", "Glacial desert", "Iron mesas", "Tidal archipelago", "High grasslands", "Twilight basin", "Gas giant", "Airless rock"]
const ROMAN := ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]
const PORTS := ["Landing", "Cross", "Wharf", "Exchange", "Harbor", "Spindle", "Watch", "Roads", "Gate", "Junction", "Ring", "Point"]

static func roll(id: int, stream: int, bound: int) -> int:
	var n := (id + 14731 + stream * 71443) & 0x7fffffff
	n = ((n ^ (n >> 16)) * 0x45d9f3b) & 0x7fffffff
	n = ((n ^ (n >> 16)) * 0x45d9f3b) & 0x7fffffff
	return (n ^ (n >> 16)) % bound

static func name_for(id: int) -> String:
	if BEACONS.has(id):
		return BEACONS[id]
	# Odd multiplier permutes all 4096 pairs without a catalogue or collisions.
	var pair := (id * 1677 + 341) % COUNT
	var prefix := pair >> 6
	return "%s %s" % [BAYER[prefix] if prefix < BAYER.size() else str(prefix - 23), CONSTELLATIONS[pair & 63]]

static func cell(id: int) -> Vector3i:
	return Vector3i(id % WIDTH, id / PLANE, (id / WIDTH) % WIDTH)

static func position_of(id: int) -> Vector3:
	var offset := Vector3(roll(id, 1, 145) - 72, roll(id, 2, 145) - 72, roll(id, 3, 145) - 72)
	var c := cell(id) - cell(HOME)
	var p := Vector3(c) * PITCH + offset * 0.01
	# Empty inter-arm lanes extend through every layer. Even the closest
	# possible pair straddling lane n exceeds the preceding drive's reach.
	for i in RIFTS.size():
		if absi(c.x) >= RIFTS[i]:
			p.x += signi(c.x) * GAPS[i]
		if absi(c.z) >= RIFTS[i]:
			p.z += signi(c.z) * GAPS[i]
	# The outer disk bends away from the ecliptic. Keep the starter
	# cluster planar and the lateral distances across each rift intact.
	var arm_x := signi(c.x) * maxi(0, absi(c.x) - 2)
	var arm_z := signi(c.z) * maxi(0, absi(c.z) - 2)
	p.y += .09 * arm_x * arm_z
	return p

static func tier_between(a: int, b: int) -> int:
	var start := cell(a) - cell(HOME)
	var end := cell(b) - cell(HOME)
	for i in range(RIFTS.size() - 1, -1, -1):
		for direction in [-1, 1]:
			if (direction * start.x >= RIFTS[i]) != (direction * end.x >= RIFTS[i]) or (direction * start.z >= RIFTS[i]) != (direction * end.z >= RIFTS[i]):
				return i + 1
	return 0

static func distance(a: int, b: int) -> float:
	return position_of(a).distance_to(position_of(b))

static func fuel_for(a: int, b: int) -> int:
	return ceili(distance(a, b) * 1.6)

static func nearby(id: int, radius: float) -> Array[int]:
	var center := cell(id)
	var span := floori((radius + 1.45) / PITCH)
	var origin := position_of(id)
	var found: Array[int] = []
	# A bend can bring different layers into range horizontally.
	for y in LAYERS:
		for z in range(maxi(0, center.z - span), mini(WIDTH, center.z + span + 1)):
			for x in range(maxi(0, center.x - span), mini(WIDTH, center.x + span + 1)):
				var other := x + z * WIDTH + y * PLANE
				if id != other and origin.distance_squared_to(position_of(other)) <= radius * radius:
					found.append(other)
	return found

## Check the entire descending route before recommending a hop. When permits
## block a shortcut the best path may temporarily increase the cell distance.
## A shortest path then decreases in hops until a descending route takes over.
static func next_hop(origin: int, destination: int, radius: float, allowed := Callable()) -> int:
	if radius < RANGES[tier_between(origin, destination)] or (allowed.is_valid() and not allowed.call(destination)):
		return -1
	if distance(origin, destination) <= radius:
		return destination
	var current := origin
	var first := -1
	var target := cell(destination)
	var goal := position_of(destination)
	while position_of(current).distance_to(goal) > radius:
		var best := -1
		var nearest := INF
		var remain := (target - cell(current)).abs()
		for other in nearby(current, radius):
			var left := (target - cell(other)).abs()
			if left.x + left.z + left.y >= remain.x + remain.z + remain.y:
				continue
			var d := position_of(other).distance_squared_to(goal)
			if d < nearest and (not allowed.is_valid() or allowed.call(other)):
				nearest = d
				best = other
		if best < 0:
			return _detour(origin, destination, radius, allowed)
		if not allowed.is_valid():
			return best
		if first < 0:
			first = best
		current = best
	return first

static func _detour(origin: int, destination: int, radius: float, allowed: Callable) -> int:
	var queue: Array[int] = [origin]
	var first := {origin: origin}
	var cursor := 0
	while cursor < queue.size():
		var current := queue[cursor]
		cursor += 1
		for other in nearby(current, radius):
			if first.has(other) or (allowed.is_valid() and not allowed.call(other)):
				continue
			first[other] = other if current == origin else first[current]
			if other == destination:
				return first[other]
			queue.append(other)
	return -1

static func star_type(id: int) -> int:
	var t := roll(id, 9, 100)
	return 2 if id == HOME else 0 if t < 39 else 1 if t < 63 else 2 if t < 81 else 3 if t < 92 else 4 if t < 98 else 5

static func binary(id: int) -> bool:
	return id == HOME - PLANE or (not BEACONS.has(id) and roll(id, 11, 47) == 0)

static func faction(id: int) -> int:
	if id in [HOME, SOL]:
		return 0
	if id == HOME - 1:
		return NEUTRAL
	if id == HOME + WIDTH:
		return 2
	if id in [HOME - WIDTH, ACHENAR]:
		return 1
	if id == HOME - PLANE:
		return 3
	if roll(id, 62, 6) == 0:
		return NEUTRAL
	var c := cell(id)
	# Neighboring ports tend to share borders, with independent enclaves.
	var region := (c.x >> 2) + 8 * (c.z >> 2) + 64 * c.y
	return roll(region if roll(id, 60, 5) else id, 61, 4)

static func law(id: int) -> String:
	if id in [SOL, ACHENAR]:
		return "Military"
	if id in [HOME, HOME - 1, HOME + 1]:
		return "Free port"
	if id == HOME + WIDTH:
		return "Pirates"
	if id == HOME - WIDTH:
		return "Police state"
	var r := roll(id, 12, 100)
	if r < 18:
		return "Pirates"
	if r < 36:
		return "Police state"
	return "Free port" if r < 73 else "Faction patrol"

static func has_pub(id: int) -> bool:
	return id in [HOME, HOME - 1, HOME + WIDTH] or roll(id, 13, 100) < 36

static func has_belt(id: int) -> bool:
	return id in [HOME, HOME - 1] or roll(id, 14, 100) < 33

static func siege(id: int) -> bool:
	return id == HOME - 2 or (not BEACONS.has(id) and roll(id, 73, 23) == 0)

static func restricted(id: int) -> bool:
	return id in [SOL, ACHENAR] or (not BEACONS.has(id) and faction(id) < 2 and roll(id, 74, 19) == 0)

static func tech(id: int) -> int:
	return 12 if restricted(id) else 1 + roll(id, 75, 11)

static func economy(id: int) -> String:
	if id == HOME:
		return "Agricultural"
	if id == HOME - 1:
		return "Industrial"
	if restricted(id):
		return "Naval"
	if tech(id) >= 9:
		return "Research"
	return ["Agricultural", "Industrial", "Refinery", "Extraction", "Commercial"][roll(id, 76, 5)]

static func climate(id: int) -> String:
	if id in [HOME, HOME - 1]:
		return "Stable"
	return ["Stable", "Stable", "Boom", "Recession", "Famine", "Embargo", "Shortage"][roll(id, 78, 7)]

static func planet_count(id: int) -> int:
	if id == HOME:
		return 5
	var t := roll(id, 15, 1000)
	return 1 if t < 165 else 2 if t < 370 else 3 if t < 604 else 4 if t < 791 else 5 if t < 904 else 6 if t < 961 else 7 if t < 986 else 8 if t < 997 else 9

static func planet(id: int, orbit: int) -> Dictionary:
	var seed_value := roll(id, 20 + orbit, 1000000000)
	var biome := roll(id, 30 + orbit, WORLDS.size())
	if orbit > 3 and roll(id, 40 + orbit, 3) == 0:
		biome = 6
	if id == HOME:
		biome = [4, 2, 3, 6, 1][orbit]
	var story: String = RESCUES.get(id, "") if orbit == 0 else ""
	var title := "%s %s" % [name_for(id), ROMAN[orbit]]
	if not story.is_empty():
		title = SectorCatalog.name_for(story)
		biome = [0, 1, 5, 4, 3, 2][SectorCatalog.AVAILABLE.find(story)]
	var landable := story.is_empty() and biome < BIOMES.size() and (id == HOME or roll(id, 50 + orbit, 100) < 43)
	var port := "Astra Station" if id == HOME and orbit == 0 else "%s %s" % [title, PORTS[seed_value % PORTS.size()]]
	return {"system_id": id, "name": title, "seed": seed_value, "biome": BIOMES[biome] if biome < BIOMES.size() else "",
		"type": WORLDS[biome], "kind": biome, "landable": landable, "story": story, "port": port,
		"radius": 2800 + seed_value % 7300 if biome != 6 else 26000 + seed_value % 46000,
		"au": 0.19 * pow(1.72, orbit) * (1.0 + float(seed_value % 40) / 100.0)}
