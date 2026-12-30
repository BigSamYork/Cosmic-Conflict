extends RefCounted
## Stable sheet order, independent of the seven rotating station seats.
const HOUSES := ["Stellar nomads", "Astral organics", "Cybernetic envoys", "Void scholars", "Planetary specialists"]
const CAST := [
	["Kaelen Vash", "The Sand-Star Drifter", "He charts safe wells by the shadows cast by passing freighters."],
	["Jaxen \"Scrap\" Thorne", "The Void Salvager", "He returns the nameplate from every hull he cuts open."],
	["High Navigator Orin Voss", "The Solar-Wind Pathfinder", "The brass crown is a working compass. Orin can sail a powerless ship home."],
	["Commander Rix Halen", "Asteroid Miner-General", "Rix measures a shift by the number of miners who come back."],
	["Zephyr Vance", "The Celestial Cartographer", "When the survey office gave the stars numbers, Zephyr kept their old names on the chart at her hip."],
	["Mara Dun", "The Sun-Scorched Outrider", "She rides ahead of the convoys to find shelter before the noon flare."],
	["Silas Vane", "The Nebula Shadow", "Through three bulkheads and a crowded bar, Silas can hear a suit losing air before its wearer does."],
	["Tavi Korr", "The Deep-Space Pathfinder", "Tavi never calls a crossing safe until she's left a line for the pilot behind her."],
	["Captain Theron Vance", "The Drift-Fleet Warden", "His patrol answers distress calls from ships without registration."],
	["Leo Kross", "The Comet-Hopper", "Leo once rode a fragment of ice all the way to a dry station."],
	["Lyra Solis", "The Phosphor-Bred Wanderer", "Her crest stores sunlight for long walks across the night side."],
	["Kael-Thas", "The Living Prism", "Every fracture in the crystal plates records a winter survived."],
	["Naia of the Azure Drift", "The Abyssal Star-Swimmer", "She follows pressure waves through flooded docks to find trapped crews."],
	["Sylas Thistle-Root", "The Bio-Synthesizer", "Blue flowers on his shoulders bloom when the air is safe to breathe."],
	["Astraea", "The Starlight Vessel", "Astraea carries a travelling observatory in the folds of a luminous mantle."],
	["Coral-Born Vane", "The Reef-Spire Sentinel", "The branching crest shelters the last seedlings of a drowned reef."],
	["Nomi Vance", "The Aurora Dancer", "Nomi teaches docking crews to signal through a radio blackout."],
	["Xylar", "The Chitinous Void-Stalker", "Four hands keep a rescue net open against a gale."],
	["Irisa", "The Nebula Weaver", "Irisa knots the patterns of distant pulsars into her veils."],
	["General Ignis", "The Star-Shard Champion", "Each shard of armour came from a different settlement under the general's protection."],
	["Archon Cygnus-4", "The Gilded Emissary", "Every gold seam marks a dispute settled without a shot."],
	["Foreman Garrick", "The Orbital Constructor", "Garrick built the first swing bridge between two moving stations."],
	["Unit 09-Vesper", "The Synthetic Scholar", "Vesper studies the jokes people tell when a rescue is finally over."],
	["Jax Mercer", "The Cyber-Drifter Pilot", "Jax ferries replacement pilots between watches and signs every manifest in ink."],
	["Apex-7", "The Void Sentry", "Apex keeps a quiet channel open for the smallest ships."],
	["Dr. Mira Vance", "The Tech-Arborist", "Her wrist instruments translate the orchard's electrical signals into music."],
	["Ironclad Vance", "The Heavy Exo-Breaker", "A salvage frame built to shear steel now opens jammed clinic doors."],
	["Vance-6", "The Cyber-Courier", "The courier carries medicine in a shockproof case under the breastplate."],
	["Chief Warrant Officer Drake", "The Deep-Space Mechanic", "Drake's two service arms can hold a seam while both hands weld it."],
	["Sector Warden Ronin", "The Cybernetic Enforcer", "Ronin traded a command post for the last patrol along the rim."],
	["Matriarch Lyria", "The Stellar Weaver", "She threads broken family routes together in a silver loom."],
	["Scholar Thaddeus", "The Chrono-Archivist", "His clocks keep the minutes that disappear from official logs."],
	["Prophet Alcyone", "The Orbit-Seer", "Her three rings predict the rare alignment of the outer ports."],
	["Brother Vane", "The Void Monk", "The beads on his sash count nights spent standing watch for strangers."],
	["High Inquisitor Malakor", "The Star-Forge Warden", "Malakor tests the grain of a weld rather than the maker's rank."],
	["Acolyte Zephyr", "The Stellar Alchemist", "Each vial holds a different colour of morning sky."],
	["The Unseen One", "The Dark-Matter Oracle", "Only a shifting outline and two pinlights answer the door."],
	["Master Elion", "The Star-Map Keeper", "Elion's chart includes the ports that paid maps leave out."],
	["Lady Celestia", "The Gravity Weaver", "Her suspended rings tremble before a passing ship reaches the windows."],
	["Pilgrim Corvus", "The Void Wanderer", "Corvus takes the slow boat to hear the stories of those working the crossing."],
	["Ambassador Vorax", "The Four-Armed Diplomat", "Vorax signs both copies of a treaty while shaking hands with the delegates."],
	["Korgath", "The Living Glacier", "The blue heart of the glacier holds a record of ancient weather."],
	["Glaucus", "The Abyssal Diver", "A pressure collar lets Glaucus work on either side of the tide gate."],
	["Chitin-Master Xylos", "The Swarm Scholar", "Xylos translates the wingbeats that guide the reed boats through fog."],
	["Captain Peregrine", "The Avian Astro-Pilot", "The goggles filter glare from twin suns without hiding the stars."],
	["Elder Sylan", "The Elongated Sage", "Sylan's long whiskers feel the vibration of an approaching train."],
	["Commander Krall", "The Scaled Heavyweight", "Krall uses a heavy tail to brace against the recoil of a salvage winch."],
	["Dr. Krix", "The Multi-Limbed Tech-Weaver", "Krix repairs life-support circuits without taking a single patient offline."],
	["Echo-9", "The Translucent Gel-Born", "Echo's pressure suit holds a small ocean lit from within."],
	["Warlord Gorr", "The Horned Nomad", "Gorr wears the last strip of a banner now cut into blankets."]
]

const ASTRA := [6, 18, 4, 26]
const CONTACTS := [CAST[ASTRA[0]-1][0], CAST[ASTRA[1]-1][0], CAST[ASTRA[2]-1][0], CAST[ASTRA[3]-1][0]]
const FLOOR := [1, 2, 3, 5, 7, 8]
const TURN := Basis(Vector3.UP, PI)
const PREVIOUS_PORT := Vector2(.61, .45)
const LAST_PORT := Vector2(.85, .79)

static func floor_cast(sector: String, draw: int, count: int, review: int) -> PackedInt32Array:
	var result := PackedInt32Array()
	result.resize(count)
	var start := (SectorCatalog.AVAILABLE.find(sector) + 1) * count + draw
	if review and review not in ASTRA:
		result[0] = review
	var slot := 1 if result[0] else 0
	for offset in FLOOR.size():
		if slot >= count:
			break
		var id: int = FLOOR[(start + offset) % FLOOR.size()]
		if id != review:
			result[slot] = id
			slot += 1
	return result

static func review_id() -> int:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--review-voyager="):
			var number := arg.trim_prefix("--review-voyager=")
			if number.is_valid_int() and int(number) in range(1, CAST.size() + 1):
				return int(number)
			push_error("Unknown voyager review number: " + number)
	return 0

static func model(id: int) -> Node3D:
	assert(id >= 1 and id <= CAST.size())
	var path := "res://assets/voyagers/v%02d.glb" % id
	var scene := load(path) as PackedScene
	if not scene:
		push_error("Missing traveller: " + path)
		return null
	return scene.instantiate()

var source: Node3D
var id: int
var lamp: StandardMaterial3D
var gaze: MeshInstance3D
var lips: MeshInstance3D
var eyes: ShaderMaterial
var chart: ShaderMaterial
var chart_panel: MeshInstance3D
var snap: MeshInstance3D
var lifeline: MeshInstance3D
var keeper: Vector3
var mandibles: Array[MeshInstance3D] = []
var compass: MeshInstance3D
var extras: Array[MeshInstance3D] = []

func _init(number: int) -> void:
	id = number
	source = model(id)
	if id == 5:
		chart_panel = source.find_child("Chart", true, false) as MeshInstance3D
		chart = ShaderMaterial.new()
		chart.shader = preload("res://shaders/voyager_chart.gdshader")
		chart.set_shader_parameter("previous_port", PREVIOUS_PORT)
		chart.set_shader_parameter("last_port", LAST_PORT)
		chart_panel.material_override = chart
		chart_panel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if id in [5, 6, 26]:
		var orbital := source.find_child("Orbital", true, false) as MeshInstance3D
		var skin := orbital.get_active_material(0) as StandardMaterial3D
		eyes = ShaderMaterial.new()
		eyes.shader = preload("res://shaders/outrider_eyes.gdshader")
		eyes.set_shader_parameter("dye", skin.albedo_texture)
		eyes.set_shader_parameter("arborist", id in [5, 26])
		eyes.set_shader_parameter("cartographer", id == 5)
		eyes.set_shader_parameter("tissue", preload("res://assets/frontier/millinery.webp"))
		orbital.material_override = eyes

func mount(part: String, parent: Node3D, origin := Vector3.ZERO, axes := Basis.IDENTITY) -> MeshInstance3D:
	var piece := source.find_child(part, true, false) as MeshInstance3D
	assert(piece != null, "Missing voyager joint " + part)
	piece.owner = null
	piece.reparent(parent, false)
	piece.transform = Transform3D(axes * TURN, origin)
	if part == "Head":
		if eyes:
			_accessory("Orbital", piece, 1.483)
		elif id == 3:
			compass = _accessory("Compass", piece, 1.483)
		elif id == 18:
			for side in 2:
				mandibles.append(_accessory("Mandible%d" % side, piece, 1.483))
		gaze = _accessory("Gaze", piece, 1.483)
		lips = _accessory("Lips", piece, 1.483)
		for index in piece.mesh.get_surface_count():
			var paint := piece.get_active_material(index) as StandardMaterial3D
			if paint and paint.emission_enabled:
				lamp = paint.duplicate()
				piece.set_surface_override_material(index, lamp)
	return piece

func _accessory(part: String, parent: MeshInstance3D, pivot: float) -> MeshInstance3D:
	var piece := source.find_child(part, true, false) as MeshInstance3D
	if piece:
		piece.owner = null
		piece.position.y -= pivot
		piece.reparent(parent, false)
	return piece

func fit_hood(rig: Skeleton3D, torso: MeshInstance3D, head: MeshInstance3D) -> void:
	var cloth := source.find_child("Hood", true, false) as MeshInstance3D
	var fabric := ArrayMesh.new()
	for surface in cloth.mesh.get_surface_count():
		var arrays := cloth.mesh.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var bones := PackedInt32Array()
		var weights := PackedFloat32Array()
		bones.resize(vertices.size() * 4)
		weights.resize(bones.size())
		for i in vertices.size():
			var follow := smoothstep(.035, .195, vertices[i].y)
			bones[i*4+1] = 1
			weights[i*4] = 1. - follow
			weights[i*4+1] = follow
		arrays[Mesh.ARRAY_BONES] = bones
		arrays[Mesh.ARRAY_WEIGHTS] = weights
		fabric.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		fabric.surface_set_material(surface, cloth.get_active_material(surface))
	# The hem rests on the jacket in chest coordinates. The crown follows
	# the skull, including its different seated scale and pivot offset.
	var skin := Skin.new()
	# Compress the hanging return, not the animated head. A rigid full-height
	# return doubles back across the cheek on deep nods (see mara_contact.py).
	var shoulder := Transform3D(Basis.from_scale(Vector3(1., .65, 1.)), Vector3.UP * .56)
	skin.add_bind(rig.find_bone("Chest"), torso.transform * shoulder)
	skin.add_bind(rig.find_bone("Head"), head.transform)
	cloth.owner = null
	cloth.get_parent().remove_child(cloth)
	cloth.transform = Transform3D.IDENTITY
	cloth.mesh = fabric
	cloth.skin = skin
	cloth.skeleton = NodePath("..")
	rig.add_child(cloth)

func finish(torso: MeshInstance3D) -> void:
	if chart:
		_accessory("Chart", torso, .913)
		_accessory("Rifle", torso, .913)
	if id == 7:
		_accessory("Receiver", torso, .913)
	if id == 8:
		snap = _accessory("Snap", torso, .913)
		lifeline = _accessory("Lifeline", torso, .913)
		assert(lifeline.get_blend_shape_count() == 1)
		keeper = snap.position
	for part in ["Aux0", "Aux1", "Tail", "Veil", "Lamp"]:
		var extra := _accessory(part, torso, .913)
		if extra:
			extras.append(extra)
	source.free()

func offer_line(beat: float) -> void:
	var amount := smoothstep(.46, .59, beat) * (1. - smoothstep(.69, .86, beat))
	lifeline.set_blend_shape_value(0, amount)
	snap.position = keeper + Vector3(-.109, .251, .251) * amount

func animate(t: float, speech: float, reduced: bool, glance: float, focus: float, blink := 0., scan := 0.) -> void:
	if chart:
		chart.set_shader_parameter("progress", .5 if reduced else .5 - .5*cos(.6*t))
	if eyes:
		eyes.set_shader_parameter("blink", blink)
		eyes.set_shader_parameter("voice", speech)
		var glance_away := .0 if reduced else .24 * tanh(4. * sin(t * 2.4))
		eyes.set_shader_parameter("look", Vector2(glance + glance_away, focus + .35 * speech))
	if lamp:
		lamp.emission_energy_multiplier = 1.1 + speech * (.25 if reduced else 1.35)
	if compass:
		compass.rotation.z = 0. if reduced else -.3 * glance + .16 * sin(.65 * t)
	if gaze:
		gaze.position.x = .007 * glance
		gaze.position.y = .182 - .005 * focus
	if lips:
		lips.scale.y = 1. + speech * 1.35
	for side in mandibles.size():
		mandibles[side].rotation.z = (1. if side else -1.) * speech * (.12 if reduced else .38)
	for piece in extras:
		var swing := 0. if reduced else sin(2.1 * t + piece.position.x * 3.)
		if piece.name == &"Lamp":
			piece.rotation.y = .32 * glance + .18 * swing
			piece.rotation.x = .24 * focus + .12 * speech
		elif piece.name == &"Tail":
			piece.rotation.y = .23 * swing
		elif piece.name == &"Veil":
			piece.rotation.x = .045 * swing
		elif id == 18:
			var side := signf(piece.position.x)
			var reach := smoothstep(.0, .78 if side > 0. else 1., scan)
			# Spread the lateral pincers to expose the reader; don't sweep
			# through the primary elbows when the key goes into the case.
			piece.rotation = Vector3(.07 * swing - reach * .22, -side * (.23 + reach * .09),
				side * (.61 + .07 * swing - reach * .43))
		else:
			piece.rotation.x = -.08 * swing - (.0 if reduced else .19 * speech)
