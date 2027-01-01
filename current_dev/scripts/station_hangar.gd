class_name StationHangar
extends Node3D

const Fittings := preload("res://scripts/hangar_fittings.gd")
const SideGantry := preload("res://scripts/side_gantry.gd")
const Workshop := preload("res://scripts/hangar_workshop.gd")
const Architecture := preload("res://scripts/port_architecture.gd")
const Nightbloom := preload("res://scripts/nightbloom.gd")
var architecture: Architecture
var bloom: Nightbloom
const Service := preload("res://scripts/service_tools.gd")
const RepairHull := preload("res://scripts/repair_hull.gd")
const RUNWAY := -25.12
const APRON := -25.325
const AFT_RACKS := [Vector3(21.12, -8.22, -45), Vector3(38.88, -8.22, -55),
	Vector3(21.12, 2.78, -72), Vector3(38.88, 2.78, -72),
	Vector3(56, -5.82, -98), Vector3(56, 7.18, -35)]
const BERTH_Z := 4.0
const WELD_GAP := 0.020
const WELD_START := 0.82
# Bare plating in imported hull coordinates, clear of the canopy and all gun fits.
# Side (height, longitudinal centre, half stroke); dorsal (lateral, longitudinal).
const BERTH_SEAMS := {
	"rook": [Vector3(0.08, 0, 0.45), Vector2(0.65, 1.0)],
	"hawk": [Vector3(0.115, -1.87, 0.26), Vector2(0.65, 1.43)],
	"emergency": [Vector3(0.01, 1.23, 0.08), Vector2(-0.55, 0.84)],
	"titan": [Vector3(-1.48, 0.045, 0.32), Vector2(0, 0.83)],
	"bastion": [Vector3(-0.34, 0.53, 0.24), Vector2(1.6, 1.75)],
}
# Mating faces in tools/fleet/hangar_crane.py, relative to each part's origin.
const TROLLEY_RAIL_TOP := 0.87
const HOIST_PICKUP := 0.63
const SCAR_SHADER := preload("res://shaders/impact_scar.gdshader")
const OIL_SHADER := preload("res://shaders/oil_slick.gdshader")
const DROP_SHADER := preload("res://shaders/oil_drop.gdshader")
const DROP_RADIUS := 0.06
const DROP_STRETCH := 1.45
const DROP_RELEASE := DROP_RADIUS * DROP_STRETCH - 0.007
const PLUME_SHADER := preload("res://shaders/engine_plume.gdshader")
const MACH_PLUME_SHADER := preload("res://shaders/mach_plume.gdshader")
const OIL_TEX := preload("res://assets/textures/hangar_oil_pool.png")
# Aft launch roster: every flyable hull that fits the launch portal's 18m x 9m aperture with margin.
const LAUNCH_ROSTER := ["engine_scout", "strike", "rook", "delta", "hawk", "escort", "titan", "scarab", "bastion",
	"tide", "emergency", "cryo", "range", "vespera", "pirate", "scarab_heavy", "traffic", "tide_heavy"]
const LAUNCH_SLOT := 30.0                       # one departure every 30 s
const LAUNCH_GO := 1.2                          # roll-out starts as the door leaves part
const LAUNCH_DOOR_OPEN := Vector2(0.2, 2.8)
const LAUNCH_T1 := 9.0                          # tunnel -> z = +56
const LAUNCH_T2 := 17.0                         # z = +56 -> +840 (deep space)
# Top surfaces of the service platforms in astra_terminal.glb.
const REPAIR_SLIPS := [
	{"pos": Vector3(38.5, -8.80, 188.0), "hull": "escort", "cut": 1.65, "roll": 0.14, "yaw": 0.22, "weld": true},
	{"pos": Vector3(37.5, -8.00, 136.0), "hull": "strike", "cut": 1.45, "roll": -0.15, "yaw": -0.24, "weld": true},
	{"pos": Vector3(38.5, -7.20, 84.0), "hull": "delta", "cut": 1.25, "roll": 0.14, "yaw": 0.20, "weld": false},
	{"pos": Vector3(37.5, -7.20, 34.0), "hull": "escort", "cut": 1.55, "roll": -0.15, "yaw": 0.24, "weld": true},
]

var parked_ships: Array[Node3D] = []
var repair_ships: Array[Node3D] = []
var hangar_lights: Array[OmniLight3D] = []
var high_accent_lights: Array[OmniLight3D] = []
var high_detail_nodes: Array[Node3D] = []
var runway_beacons: Array[OmniLight3D] = []
var weld_arcs: Array[Dictionary] = []
var oil_leaks: Array[Dictionary] = []
var hull_leaks: Array[Dictionary] = []
var berth_leak: Dictionary = {}
var workshop: Workshop
var runway_material := ShaderMaterial.new()
var traffic_finish: ShaderMaterial
var scissor_lifts: Array[Dictionary] = []
var radar_domes: Array[Node3D] = []
var marine_radars: Array[Node3D] = []
var gun_heads: Array[Node3D] = []
var lifts: Array[SideGantry] = []
var bridge_cranes: Array[Dictionary] = []
var crane_shuttles: Array[CraneShuttle] = []
var repair_robots: Array[Dictionary] = []
var repair_drones: Array[Dictionary] = []
var traffic_ships: Array[Dictionary] = []
var launch_ships: Array[Dictionary] = []   # aft launch roster (in roster order)
var dock_ships: Array[Dictionary] = []
var launch_portal: LaunchPortal
var humanoid_robot: Node3D
var humanoid_arm: Node3D
var humanoid_crew: HumanoidCrew
var hangar_voyagers: HangarVoyagers
# Stbd bay 3 (across from the humanoid pad, the farthest bay crane 1 can reach) holds the supply crate.
var supply_slip: Node3D
var supply_crate: SupplyCrate
var crane_cam_mount: Node3D
var player_berth_ship: Node3D
var player_shadow: MeshInstance3D
var berth_light: SpotLight3D
var bay_clean: ShaderMaterial
var bay_worn: ShaderMaterial
var bay_pilot: ShaderMaterial
var bay_pilot_equip: ShaderMaterial
var player_scar_material: ShaderMaterial
var player_damage_fraction: float = 0.0
var berth_repair_progress: float = 0.0
var berth_surface: TriangleMesh
var berth_frame: Transform3D
var berth_repair_bots: Array[Dictionary] = []
var berth_repair_drone: Dictionary = {}
var player_berth_key: String = ""
var player_berth_half_extents := Vector3.ZERO
var docked_view_active: bool = false
var docked_session_start: float = 0.0
var repair_session_age: float = 0.0
var had_docked_visit: bool = false
var age: float = 0.0
static var reduced_effects: bool = false
static var graphics_quality: int = 1
static var plume_mesh_cache: ArrayMesh

# Each station owns its coordinate frame. Only the two finishes are shared
# by the parked fleet, including the stripped sections in the repair slips.
static func berth_finish(clean: bool) -> ShaderMaterial:
	var finish := ShaderMaterial.new()
	finish.shader = preload("res://shaders/berthed_hull.gdshader")
	finish.set_shader_parameter("weathered", not clean)
	finish.set_shader_parameter("hull_detail_transform", Vector4(0, 0, 0, -1.0 if clean else 1.0))
	finish.set_shader_parameter("hull_grime_tex", FleetArt.HULL_GRIME)
	finish.set_shader_parameter("hull_scars_tex", FleetArt.HULL_SCARS)
	finish.set_shader_parameter("hull_detail_tex", FleetArt.HULL_HIGH_DETAIL)
	finish.set_shader_parameter("hull_repair_mask_tex", FleetArt.HULL_REPAIR_MASK)
	return finish

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED and bay_clean != null and is_inside_tree():
		_update_reflections()
	elif what == NOTIFICATION_PREDELETE:
		# Crane plans hold closures over themselves; break those cycles so they are freed with the hangar.
		for shuttle in crane_shuttles:
			shuttle.dispose()
		crane_shuttles.clear()
		if is_instance_valid(humanoid_crew) and humanoid_crew.resupply != null:
			humanoid_crew.resupply.dispose()

func _update_reflections() -> void:
	var from_world := global_transform.affine_inverse()
	bay_clean.set_shader_parameter("bay_from_world", from_world)
	bay_worn.set_shader_parameter("bay_from_world", from_world)
	bay_pilot.set_shader_parameter("bay_from_world", from_world)
	bay_pilot_equip.set_shader_parameter("bay_from_world", from_world)
	traffic_finish.set_shader_parameter("bay_from_world", from_world)

func _init(system := Architecture.Atlas.HOME, orbit := 0) -> void:
	architecture = Architecture.new(system, orbit)

func _ready() -> void:
	bay_clean = berth_finish(true)
	bay_worn = berth_finish(false)
	bay_pilot = berth_finish(true)
	bay_pilot_equip = berth_finish(true)
	traffic_finish = berth_finish(true)
	traffic_finish.set_shader_parameter("parked", false)
	player_scar_material = ShaderMaterial.new()
	player_scar_material.shader = SCAR_SHADER
	player_scar_material.set_shader_parameter(&"cold", false)
	player_scar_material.set_shader_parameter(&"repair_fade", 0.0)
	set_notify_transform(true)
	_update_reflections()
	# One of the overhead strips casts a pool of light across the central
	# berth. The other lamps keep their baked response on the deck.
	berth_light = SpotLight3D.new()
	berth_light.name = "BerthLight"
	berth_light.position = Vector3(26.0, 40.5, 10.0)
	berth_light.basis = Basis.looking_at(Vector3(0, RUNWAY, BERTH_Z) - berth_light.position)
	berth_light.light_energy = 1.65 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 4.25
	berth_light.light_color = Color("#ffebd5").lerp(architecture.starboard_light, 0.38)
	berth_light.spot_range = 112
	berth_light.spot_angle = 23
	berth_light.spot_angle_attenuation = 1.7
	berth_light.spot_attenuation = 0.25
	berth_light.shadow_opacity = 0.94
	berth_light.shadow_blur = 2.0
	berth_light.shadow_bias = 0.05
	berth_light.hide()
	var terminal := Node3D.new() if architecture.interior != null else EncounterArt.station()
	if architecture.interior != null and architecture.shell == Architecture.Shell.RING:
		var ring := MeshInstance3D.new()
		ring.name = "Annulus"
		ring.mesh = FleetArt.rigid_links(FleetArt.mesh_for("astra_terminal", "ground"), 3)[1]
		ring.material_override = FleetArt.hull_material
		ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		terminal.add_child(ring)
	elif architecture.shell == Architecture.Shell.NIGHTBLOOM:
		var hull: MeshInstance3D = terminal.get_child(0)
		hull.mesh = FleetArt.rigid_links(hull.mesh, 3)[0]
	add_child(terminal)
	architecture.build(self, terminal)
	if architecture.shell == Architecture.Shell.NIGHTBLOOM:
		bloom = Nightbloom.new()
		add_child(bloom)
		bloom.grow(self, terminal)
	var strip := IndustrialArt.new()
	strip.box(Vector3(0, RUNWAY - 0.44, 50), Vector3(23.6, 0.88, 400), Color("#47515a"), 0.08, Basis.IDENTITY, IndustrialArt.FRAME)
	for z in range(-146, 249, 8):
		strip.box(Vector3(0, RUNWAY + 0.002, z), Vector3(23.55, 0.008, 0.045), IndustrialArt.SEAL)
		strip.box(Vector3(0, RUNWAY + 0.009, z + 1.7), Vector3(0.18, 0.011, 2.6), Color("#ab9d7d"))
	for side: float in [-1, 1]:
		strip.box(Vector3(12.5 * side, APRON + 0.2, 50), Vector3(1.35, 0.42, 400), IndustrialArt.SEAL)
		strip.box(Vector3(13.4 * side, APRON + 0.12, 50), Vector3(0.25, 0.26, 400), IndustrialArt.ALLOY)
	runway_material.shader = preload("res://shaders/hangar_runway.gdshader")
	runway_material.set_shader_parameter("wear_map", FleetArt.HULL_GRIME)
	runway_material.set_shader_parameter("apron", Workshop.APRON)
	if bloom != null:
		bloom.coat_deck(runway_material)
	elif architecture.district != null:
		architecture.district.coat_deck(runway_material)
	elif architecture.interior != null:
		architecture.interior.coat_deck(runway_material)
	if architecture.interior != null:
		for finish: ShaderMaterial in [bay_clean, bay_worn, bay_pilot, bay_pilot_equip, traffic_finish, runway_material]:
			finish.set_shader_parameter("hall_lights", architecture.interior.hall_lights)
		bay_clean.set_shader_parameter("nav_tint", architecture.port_light)
		bay_worn.set_shader_parameter("nav_tint", architecture.starboard_light)
		traffic_finish.set_shader_parameter("nav_tint", architecture.port_light)
	add_child(strip.instance(runway_material))
	var parked := architecture.fleet if not architecture.fleet.is_empty() else ["engine_scout", "strike", "delta", "escort"]
	for side in [-1.0, 1.0]:
		for row in range(4):
			var design: int = (row + (1 if side > 0 else 0)) % parked.size()
			var ship := FleetArt.model(parked[design])
			ship.get_child(0).material_override = bay_clean if row % 2 == 0 else bay_worn
			ship.name = "ParkedShip%d" % parked_ships.size()
			ship.set_meta("design", design)
			var bay: Vector3 = EncounterArt.PARKING_BAYS[row]
			ship.position = Vector3(side * bay.x, bay.y, bay.z)
			ship.rotation.y = side * PI * 0.1
			var gear := StageArt.landing_gear(ship, ship.get_child(0).name)
			var deck_y := -8.22 if row < 2 else 2.78
			ship.position.y = deck_y + float(gear.get_meta("height"))
			var ship_box: AABB = ship.get_child(0).mesh.get_aabb()
			var spot := StageArt.shadow(self, Vector3(ship.position.x, deck_y, ship.position.z), Vector2(ship_box.size.x * 0.78, ship_box.size.z * 0.72))
			spot.rotation.y = ship.rotation.y
			add_child(ship)
			parked_ships.append(ship)

		# Populate active drydock repair slips along the landing corridor (z = +192 down to +20)
		for idx in range(REPAIR_SLIPS.size()):
			_build_repair_slip(side, idx, REPAIR_SLIPS[idx])

		# Multi-bay overhead concourse OmniLight3D point lights + glowing lamp pods
		for z_bay: float in [192.0, 136.0, 80.0, 24.0, -38.0, -102.0]:
			var warm_side: bool = side > 0.0
			var tint := architecture.starboard_light if warm_side else architecture.port_light
			var y_lamp := 12.5 if z_bay > 154.0 else 25.5
			_add_point_light(Vector3(side * 42.0, y_lamp, z_bay), tint, 3.2 - architecture.wear, 68.0, true)

		# Overhead animated cargo gantries spanning both the forward repair bays and aft overhaul hall
		# Original hanger Z, clear deck strip Z, floor elevation.
		for bay: Vector3 in [Vector3(132, 124, REPAIR_SLIPS[1].pos.y), Vector3(44, 49.4, REPAIR_SLIPS[3].pos.y), Vector3(-56, -44.8, -8.22)]:
			var hoist := SideGantry.new()
			hoist.name = "SideGantry_%d" % lifts.size()
			hoist.build(side, bay.x + (8.0 if side < 0.0 else 0.0), bay.y, bay.z, 26.0 + lifts.size() * 11.0)
			add_child(hoist)
			if bloom != null:
				bloom.graft_hoist(hoist)
			elif architecture.interior != null:
				hoist.get_node("DropTrack").material_override = architecture.interior.lining
			lifts.append(hoist)
			var crane_spot := _add_point_light(Vector3(side * 35.0, 17.5, bay.y), Color("#ffe0a6"), 2.35, 38.0, false)
			high_accent_lights.append(crane_spot)

		# High-detail runway apron approach lights pulsing smoothly along the 400 m guideway
		for idx_r in range(5):
			var rz: float = 196.0 - idx_r * 58.0
			var inset := IndustrialArt.new()
			StageArt.flash_panel(inset, Vector3(side * 12.5, -24.80, rz), Basis(Vector3.UP, PI * 0.5), Color("#7db9b5"), 2.1)
			add_child(inset.instance())
			var beacon := _add_point_light(Vector3(side * 12.5, -24.1, rz), Color("#6effc8") if idx_r % 2 == 0 else Color("#6be0ff"), 1.75, 28.0, false)
			high_accent_lights.append(beacon)
			runway_beacons.append(beacon)

	if architecture.shell == Architecture.Shell.RING:
		_build_ring_equipment()
	_build_bridge_cranes()
	if humanoid_crew != null and supply_crate != null:
		humanoid_crew.setup_resupply(self, supply_crate)
	# Cranes 0 and 2 shuttle an engine and two freight boxes between the pads facing each other.
	var box_ids: Array[String] = ["hangar_cargo_box_a", "hangar_cargo_box_b"]
	for spec: Array in [[0, "RepairBay_Port_2", "RepairBay_Stbd_2", 0.0], [2, "RepairBay_Port_0", "RepairBay_Stbd_0", 0.5]]:
		var shuttle := CraneShuttle.new()
		shuttle.setup(self, spec[0], get_node(spec[1]), get_node(spec[2]), box_ids, 0.0)
		shuttle.phase = shuttle.period * float(spec[3])
		crane_shuttles.append(shuttle)
		box_ids.reverse()
	_build_floor_oil_pools()
	_build_flight_traffic()
	_build_berth_repair_crew()
	hangar_voyagers = HangarVoyagers.new()
	hangar_voyagers.setup(self)
	add_child(hangar_voyagers)
	add_child(berth_light)
	apply_graphics_quality(graphics_quality)
	advance(0.0)

func _build_ring_equipment() -> void:
	for i in 6:
		var mount := _radial_mount(i * TAU / 6 + PI / 12, 231, 0.93)
		radar_domes.append(_scanner(mount, "survey_dish", Vector3(0, 10.84, 0), 1.0))
	for i in 4:
		var mount := _radial_mount(i * TAU / 4, 226, 1.51)
		StageArt.fitting(mount, "side_bracket", Fittings.side_bracket)
		marine_radars.append(_scanner(mount, "fleet_dish", Vector3(6.27, 8.18, 0), 0.61))
		marine_radars.append(_scanner(mount, "fleet_dish", Vector3(0, 14.87, 0), 0.78))
	for i in range(8):
		var angle: float = (i + 0.25) * TAU / 8
		var mount := Node3D.new()
		mount.position = Vector3(cos(angle) * 168.0, 6.0 + sin(angle) * 168.0, 241.94)
		mount.rotation.x = PI * 0.5
		add_child(mount)
		mount.add_child(VectorArt.turret_base())
		var head: Node3D = VectorArt.turret_head()
		head.position.y = 2
		mount.add_child(head)
		gun_heads.append(head)

func _radial_mount(angle: float, z: float, rise: float) -> Node3D:
	var mount := Node3D.new()
	mount.position = Vector3(cos(angle) * 192.24, 6.0 + sin(angle) * 192.24, z)
	mount.rotation.z = angle - PI / 2
	add_child(mount)
	StageArt.fitting(mount, "ring_foot", Fittings.pedestal_foot)
	var pedestal := FleetArt.model("radar_pedestal", "ground")
	pedestal.scale.y = rise
	pedestal.position.y = 0.42 + rise * 0.355
	mount.add_child(pedestal)
	return mount

func _scanner(mount: Node3D, id: String, pivot: Vector3, ratio: float) -> Node3D:
	var scanner := FleetArt.model(id, "ground")
	scanner.scale = Vector3.ONE * ratio
	scanner.position = pivot
	mount.add_child(scanner)
	return scanner

func add_clinic_reeds() -> void:
	if has_node("ClinicReeds"):
		return
	# Near corner of the port repair deck, out of the approach lane.
	var planter := Node3D.new()
	planter.name = "ClinicReeds"
	planter.position = Vector3(-25.8, REPAIR_SLIPS[3]["pos"].y + 1.6, 18.7)
	planter.rotation.y = -0.36
	add_child(planter)
	StageArt.fitting(planter, "stand", Fittings.clinic_stand)
	StageArt.fitting(planter, "planter", StageArt.planter)
	StageArt.shadow(planter, Vector3.DOWN * 1.6, Vector2(1.55, 0.72))

func _update_berth_light() -> void:
	if berth_light == null:
		return
	var occupied := docked_view_active and player_berth_ship != null
	berth_light.visible = occupied and graphics_quality == 2
	berth_light.shadow_enabled = berth_light.visible

func apply_graphics_quality(level: int) -> void:
	graphics_quality = clampi(level, 0, 2)
	_update_berth_light()
	reduced_effects = graphics_quality == 0
	var high := graphics_quality == 2
	if high and workshop == null:
		workshop = Workshop.new()
		workshop.build(self)
		add_child(workshop)
		_build_hull_leaks()
		if player_berth_ship != null:
			_fit_berth_leak()
	if workshop != null:
		workshop.set_active(high, runway_material)
	for bot in repair_robots:
		bot["task"].visible = high
	for bot in berth_repair_bots:
		bot["task"].visible = high and is_berth_repair_welding()
	if not berth_repair_drone.is_empty():
		berth_repair_drone["task"].visible = high and is_berth_repair_welding()
	if humanoid_crew != null:
		humanoid_crew.apply_quality(graphics_quality, reduced_effects)
	if hangar_voyagers != null:
		hangar_voyagers.apply_quality(graphics_quality, reduced_effects)
	for i in range(hangar_lights.size()):
		var lamp := hangar_lights[i]
		if high_accent_lights.has(lamp):
			lamp.visible = graphics_quality >= 2
		elif graphics_quality == 0:
			lamp.visible = (i % 4) == 0
		else:
			lamp.visible = true
	for detail_node in high_detail_nodes:
		if is_instance_valid(detail_node):
			detail_node.visible = graphics_quality >= 2
	for entry in traffic_ships:
		entry["node"].get_child(0).material_override = traffic_finish if high else FleetArt.hull_material
		var line_plume: Node3D = entry["line_plume"]
		var glow_plume: Node3D = entry["glow_plume"]
		var glow_light: OmniLight3D = entry["glow_light"]
		line_plume.visible = graphics_quality < 2
		glow_plume.visible = graphics_quality >= 2
		glow_light.visible = graphics_quality >= 2 and docked_view_active
	if high:
		_update_oil_and_reflections()

func _add_point_light(at: Vector3, tint: Color, energy: float, radius: float, fixture: bool = false) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = tint
	light.light_energy = energy
	light.omni_range = radius
	light.omni_attenuation = 1.15
	light.shadow_enabled = false
	add_child(light)
	hangar_lights.append(light)
	if fixture:
		var kit := IndustrialArt.new()
		var side := signf(at.x)
		var mount: Vector3
		if at.y > 9.0:
			# The forward pier has no ceiling. Carry its fixtures on the outside
			# wall instead of suspending them above the open approach.
			mount = Vector3(side * 78.0, 11.8, at.z) if at.z > 154 else Vector3(at.x, 42.0, at.z)
		else:
			mount = Vector3(at.x - side * 2.4, at.y - 6.90, at.z)
		var neck := at + Vector3.UP * 0.58
		kit.rail(mount, neck, Vector2(0.25, 0.31), IndustrialArt.IRON)
		if at.z > 154 and at.y > 9.0:
			kit.rail(mount - Vector3.UP * 5.2, mount.lerp(neck, 0.8), Vector2(0.24, 0.29), IndustrialArt.IRON)
		StageArt.flash_panel(kit, neck, Basis(Vector3.RIGHT, PI), tint.lightened(0.36), 2.65 if at.y > 9 else 1.6)
		add_child(kit.instance())
	return light

func _apply_battle_scars(surface: MeshInstance3D, seed_offset: float, humanoid_two_scar: bool = false) -> void:
	var scar := ShaderMaterial.new()
	scar.shader = SCAR_SHADER
	scar.set_shader_parameter(&"cold", true)
	var bounds := surface.mesh.get_aabb()
	var c := bounds.get_center()
	var s := bounds.size * 0.28
	var strikes: PackedVector4Array
	var axes: PackedVector3Array
	if humanoid_two_scar:
		strikes = PackedVector4Array([
			Vector4(-1.12, 1.54, -1.86, 0.80),
			Vector4(1.14, 1.02, 0.52, 1.18),
			Vector4(0.0, 0.0, 0.0, 0.0),
		])
		axes = PackedVector3Array([
			Vector3(0.20, 0.92, -0.33).normalized(),
			Vector3(-0.14, 0.96, 0.24).normalized(),
			Vector3.UP,
		])
	else:
		strikes = PackedVector4Array([
			Vector4(c.x - s.x * 0.5, c.y + s.y * 0.35, c.z - s.z * 0.3, maxf(1.4, s.length() * 0.34)),
			Vector4(c.x + s.x * 0.4, c.y + s.y * 0.25, c.z + s.z * 0.25, maxf(1.2, s.length() * 0.28)),
			Vector4(c.x + sin(seed_offset) * s.x * 0.3, c.y + s.y * 0.4, c.z, maxf(1.1, s.length() * 0.24)),
		])
		axes = PackedVector3Array([
			Vector3(0.35, 0.82, -0.45).normalized(),
			Vector3(-0.42, 0.78, 0.46).normalized(),
			Vector3(0.15, 0.94, 0.31).normalized(),
		])
	scar.set_shader_parameter("strikes", strikes)
	scar.set_shader_parameter("axes", axes)
	surface.material_overlay = scar

func _stripped_hull(mesh: Mesh) -> MeshInstance3D:
	var plate := MeshInstance3D.new()
	plate.mesh = mesh
	plate.material_override = bay_worn
	plate.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return plate

func _build_supply_bay(slip: Node3D) -> void:
	slip.name = "SupplyBay_Stbd_3"
	supply_slip = slip
	supply_crate = SupplyCrate.new()
	supply_crate.build()
	# Inboard half of the deck: every packed part stays inside crane 1's trolley reach (|x| <= 36.6m).
	supply_crate.position = Vector3(31.0, 0.0, 29.6) - Vector3(slip.position.x, 0.0, slip.position.z)
	slip.add_child(supply_crate)
	StageArt.shadow(slip, supply_crate.position, Vector2(SupplyCrate.SIZE.x * 0.52, SupplyCrate.SIZE.z * 0.515), 0.74)
	# Same bay lamp as the other slips (its fixture stands clear of the crate's footprint).
	_add_point_light(slip.position + Vector3(4.2, 6.76, 12.9), Color("#ffce98"), 2.85, 36.0, true)

func _build_repair_slip(side: float, idx: int, spec: Dictionary) -> void:
	var hull_id: String = spec["hull"]
	if not architecture.fleet.is_empty():
		hull_id = architecture.fleet[(idx + (1 if side > 0 else 0)) % architecture.fleet.size()]
	var fixture_key := "%s_%d" % [hull_id, idx]
	var cut_side := 1.0 if (idx % 2 == 0) else -1.0
	var is_humanoid_slip := side < 0.0 and idx == 3
	var meshes := RepairHull.sections(hull_id, cut_side, float(spec["cut"]))
	var bay_pos: Vector3 = spec["pos"]
	var slip := Node3D.new()
	slip.name = "RepairBay_%s_%d" % ["Port" if side < 0 else "Stbd", idx]
	slip.position = Vector3(side * bay_pos.x, bay_pos.y, bay_pos.z)
	add_child(slip)
	architecture.mark_pad(slip, side)
	if bloom != null:
		bloom.graft_slip(slip)
	if side > 0.0 and idx == 3:
		_build_supply_bay(slip)
		return

	# Clear the apron even under the banked low wing. Four adjustable jacks
	# terminate on the skin, measured with the actual roll and yaw applied.
	var craft := Node3D.new()
	craft.name = "DamagedShip_%s_%d" % [hull_id, repair_ships.size()]
	craft.rotation = Vector3(0.04 if idx % 2 == 0 else -0.03, side * float(spec["yaw"]), side * float(spec["roll"]))
	var box := StageArt.bounds(meshes[0], craft.basis)
	craft.position.y = 0.91 - box.position.y
	var body := _stripped_hull(meshes[0])
	_apply_battle_scars(body, idx * 3.7 + side, is_humanoid_slip)
	craft.add_child(body)
	var rib_node := StageArt.fitting(craft, "rib_" + fixture_key, RepairHull.torn_edge.bind(meshes[0], cut_side, true))
	slip.add_child(craft)
	repair_ships.append(craft)
	var stand_node := StageArt.fitting(slip, "stand_%s_%d" % [fixture_key, side], RepairHull.support_stand.bind(meshes[0], craft.transform))
	var occlusion := StageArt.shadow(slip, Vector3.ZERO, Vector2(box.size.x * 0.79, box.size.z * 0.67))
	occlusion.rotation.y = craft.rotation.y

	# Long nacelles occupy two carts alongside the hull. The shorter wings
	# are parked further aft so the manipulator can pass between them.
	var severed := _stripped_hull(meshes[1])
	severed.name = "RemovedPanel"
	severed.rotation = Vector3(0, 0, -0.05 * cut_side)
	var piece := StageArt.bounds(meshes[1], severed.basis)
	# The staffed slip is restocked by crane 1; its hook stops at station Z 39.5.
	var long_load := piece.size.z > 12 or is_humanoid_slip
	var center := Vector3(cut_side * (8.58 if long_load else 7.24), 0, 0.6 if long_load else 9.14)
	var cart_count := 2 if long_load else 1
	var dolly_nodes: Array[Node3D] = []
	var dolly_shadows: Array[Node3D] = []
	for i in cart_count:
		var pos := center + Vector3.BACK * ((float(i) - 0.5) * piece.size.z * 0.5 if long_load else 0.0)
		var cart := StageArt.fitting(slip, "dolly", Fittings.dolly)
		cart.position = pos
		cart.scale.x = maxf(0.683, piece.size.x / 4.2)
		cart.scale.z = maxf(1.0, piece.size.z / (5.26 * cart_count))
		var cart_sh := StageArt.shadow(slip, pos, Vector2(2.96 * cart.scale.x, 3.7 * cart.scale.z))
		dolly_nodes.append(cart)
		dolly_shadows.append(cart_sh)
	severed.position = center - piece.get_center()
	severed.position.y = 0.745 - piece.position.y
	var torn_node := StageArt.fitting(severed, "torn_" + fixture_key, RepairHull.torn_edge.bind(meshes[1], -cut_side, false))
	slip.add_child(severed)
	var load_pose := Transform3D(severed.basis, severed.position - center)
	var blocks := StageArt.fitting(slip, "supports_" + fixture_key, RepairHull.saddles.bind(meshes[1], load_pose, piece.size))
	blocks.position = center
	slip.set_meta("body_box", AABB(box.position + craft.position, box.size))
	slip.set_meta("cart", center)
	slip.set_meta("cart_half", Vector2(maxf(1.48, piece.size.x * 0.51), maxf(2.6, piece.size.z * 0.5)))
	slip.set_meta("panel_box", AABB(piece.position + severed.position, piece.size))

	var intact_edge := absf(box.position.x if cut_side > 0 else box.end.x)
	var stand_x := -cut_side * clampf(intact_edge + 1.89, 7.42, 8.47)
	if architecture.interior != null:
		# The crane lowers the whole rotated load, including the thruster collars.
		var envelope := craft.transform * StageArt.bounds(meshes[0])
		var reach := envelope.end.x if cut_side < 0 else -envelope.position.x
		stand_x = -cut_side * maxf(absf(stand_x), reach + 1.89)
	var scaffold := StageArt.fitting(
		slip,
		"humanoid_tower" if is_humanoid_slip else "service_tower",
		Fittings.humanoid_scaffold if is_humanoid_slip else Fittings.scaffold
	)
	scaffold.position = Vector3(stand_x, 0, -4.35)
	StageArt.shadow(slip, scaffold.position, Vector2(2.46, 4.03), 0.38)
	var pads := PackedVector3Array()
	for x: float in [-1.22, 1.22]:
		for z: float in [-2.68, 0, 2.68]:
			pads.append(Vector3(x, 0, z))
	StageArt.contacts(scaffold, pads, Vector2(0.64, 0.59))
	var lift := FleetArt.model("hangar_scissor_lift", "ground")
	lift.name = "ScissorLift"
	lift.position = Vector3(stand_x, 0, 3.5)
	slip.add_child(lift)
	StageArt.shadow(slip, lift.position, Vector2(2.62, 3.14), 0.76)
	StageArt.contacts(lift, [Vector3(1.35, 0, -1.67), Vector3(1.35, 0, 1.67),
			Vector3(-1.35, 0, -1.67), Vector3(-1.35, 0, 1.67)], Vector2(0.66, 0.85))
	var entry := {"node": lift, "phase": idx * 1.3 + (0.9 if side > 0 else 0.0)}
	scissor_lifts.append(entry)

	_add_point_light(slip.position + Vector3(-cut_side * 4.2, 6.76, 12.9),
			Color("#ffce98") if side > 0 else Color("#a8d1e9"), 2.85, 36.0, true)
	var point := craft.transform * RepairHull.lip(meshes[0], -0.28)
	var phase := idx * 1.65 + (0.0 if side < 0.0 else 2.2)
	var bot := Service.manipulator(slip, cut_side, point, phase)
	repair_robots.append(bot)
	var arc_entry: Dictionary = {}
	if bool(spec["weld"]):
		var flash := _add_point_light(slip.position + point + Vector3.UP * 0.082, Color("#b6deff"), 1.85, 9.8)
		var sparks := Service.weld(cut_side)
		sparks.position = point
		slip.add_child(sparks)
		arc_entry = {"light": flash, "sparks": sparks, "phase": phase}
		weld_arcs.append(arc_entry)
	var drone_entry := Service.inspector(slip, craft, cut_side, phase * 1.12)
	repair_drones.append(drone_entry)

	if is_humanoid_slip:
		humanoid_crew = HumanoidCrew.new()
		slip.add_child(humanoid_crew)
		humanoid_crew.setup(slip, craft, stand_x, {
			"station": self,
			"hull_id": hull_id,
			"hull_material": bay_worn,
			"meshes": meshes,
			"severed": severed,
			"rib_node": rib_node,
			"torn_node": torn_node,
			"stand_node": stand_node,
			"occlusion": occlusion,
			"dolly_nodes": dolly_nodes,
			"dolly_shadows": dolly_shadows,
			"saddle_blocks": blocks,
			"lift_entry": entry,
			"welding_bot": bot,
			"weld_arc": arc_entry,
			"inspector_drone": drone_entry,
		})
		humanoid_robot = humanoid_crew.pelvis

func _build_floor_oil_pools() -> void:
	# X and Z are under the inner edge of each maintenance platform.
	# Y is the underside of its casting, in the terminal's coordinate frame.
	var pool_spots := [
		Vector3(-25.0, -8.645, 28), Vector3(25.6, -8.645, 78),
		Vector3(-25.0, -9.445, 140), Vector3(25.0, -10.245, 190),
		Vector3(-21.1, -9.45, -54)
	]
	for i in pool_spots.size():
		var outlet: Vector3 = pool_spots[i]
		var holder := Node3D.new()
		holder.position = Vector3(outlet.x, APRON + 0.013, outlet.z)
		add_child(holder)
		high_detail_nodes.append(holder)
		var lip := Vector3.UP * (outlet.y - holder.position.y - 0.68)
		var drain := IndustrialArt.new()
		drain.box(lip + Vector3.UP * 0.54, Vector3(0.58, 0.33, 0.90), IndustrialArt.IRON, 0.06)
		drain.rod(lip + Vector3.UP * 0.01, lip + Vector3.UP * 0.45, 0.076, IndustrialArt.ALLOY, IndustrialArt.STEEL, 20)
		drain.rod(lip + Vector3.UP * 0.28, lip + Vector3.UP * 0.39, 0.125, IndustrialArt.IRON, IndustrialArt.FRAME, 6)
		drain.hoop(lip + Vector3.UP * 0.28, Vector3.UP, 0.084, 0.015, IndustrialArt.ALLOY)
		drain.rod(lip, lip + Vector3.UP * 0.055, 0.074, Color("#080a0b"), IndustrialArt.FRAME, 20)
		drain.hoop(lip, Vector3.UP, 0.078, 0.018, IndustrialArt.IRON)
		holder.add_child(drain.instance())
		var size := Vector2(4.3 + 1.5 * sin(i * 5.4), 3.75 + 1.17 * cos(i * 2.1))
		oil_leaks.append(_oil_pool(holder, lip.y, size, i))

func _oil_pool(holder: Node3D, height: float, size: Vector2, index: int) -> Dictionary:
	var quad := QuadMesh.new()
	quad.size = size
	quad.orientation = PlaneMesh.FACE_Y
	var mat := ShaderMaterial.new()
	mat.shader = OIL_SHADER
	mat.set_shader_parameter(&"oil_tex", OIL_TEX)
	mat.set_shader_parameter("station_point", holder.position)
	mat.set_shader_parameter("pattern", float(index))
	var puddle := MeshInstance3D.new()
	puddle.mesh = quad
	puddle.material_override = mat
	puddle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(puddle)
	var sphere := SphereMesh.new()
	sphere.radius = DROP_RADIUS
	sphere.height = DROP_RADIUS * 2.0
	sphere.radial_segments = 28
	sphere.rings = 18
	var drop := MeshInstance3D.new()
	drop.mesh = sphere
	var drop_mat := ShaderMaterial.new()
	drop_mat.shader = DROP_SHADER
	drop.material_override = drop_mat
	drop.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(drop)
	return {"holder": holder, "material": mat, "drop": drop, "drip_h": height,
		"flight": sqrt((height - DROP_RELEASE - DROP_RADIUS) / 4.905), "phase": index * 0.739}

func _build_hull_leaks() -> void:
	for i in repair_ships.size():
		var craft := repair_ships[i]
		var pad := craft.get_parent() as Node3D
		# Use the original banked pose even if High is selected during resupply.
		var frame := humanoid_crew.craft_init_xf if craft == humanoid_crew.craft else craft.transform
		var inv := frame.affine_inverse()
		var body := craft.get_child(0) as MeshInstance3D
		var socket := Vector3(0.0, 0.0, -3.4)
		if architecture.interior != null:
			socket.z = body.mesh.get_aabb().position.z * 0.38
		var local := RepairHull.sample(body.mesh, inv * socket, inv.basis * Vector3.UP)
		if not local.is_finite():
			push_error("No underside for oil outlet on %s" % craft.name)
			continue
		var holder := Node3D.new()
		holder.name = "HullLeak_%s" % craft.name
		holder.position = pad.position + socket + Vector3.UP * 0.023
		add_child(holder)
		high_detail_nodes.append(holder)
		var height := (frame * local).y - 0.023
		var leak := _oil_pool(holder, height, Vector2(3.44, 2.61), oil_leaks.size() + i)
		leak["craft"] = craft
		leak["outlet"] = local
		var wet := IndustrialArt.new()
		wet.oval(Vector3.ZERO, Vector3(0.15, 0.042, 0.12), Color("#120e0b"), IndustrialArt.STEEL)
		var weep := wet.instance()
		weep.position = Vector3.UP * height
		holder.add_child(weep)
		leak["bead"] = weep
		hull_leaks.append(leak)

func _fit_berth_leak() -> void:
	var ship := player_berth_ship
	var mesh: Mesh = ship.get_child(0).mesh
	var surface := mesh.generate_triangle_mesh()
	var at := Vector3(0, RUNWAY + 0.024, BERTH_Z)
	var inverse := ship.transform.affine_inverse()
	var hit := surface.intersect_segment(inverse * at, inverse * (at + Vector3.UP * 20.0))
	if hit.is_empty():
		push_error("No belly contact for berth leak: %s" % player_berth_key)
		return
	var holder := Node3D.new()
	holder.name = "BerthLeak"
	holder.position = at
	holder.hide()
	workshop.add_child(holder)
	var source: Vector3 = ship.transform * hit.position
	berth_leak = _oil_pool(holder, source.y - at.y, Vector2(2.58, 2.06), 12)

func _update_oil_and_reflections() -> void:
	var positions := Vector3.ZERO
	for i in bridge_cranes.size():
		positions[i] = bridge_cranes[i]["bridge"].position.z
	for finish: ShaderMaterial in [bay_clean, bay_worn, bay_pilot, bay_pilot_equip, traffic_finish]:
		finish.set_shader_parameter("bridge_z", positions)
	for leak in oil_leaks:
		_advance_oil(leak, positions)
	if not berth_leak.is_empty():
		berth_leak.holder.visible = _needs_berth_repair()
		if berth_leak.holder.visible:
			_advance_oil(berth_leak, positions)
	for leak in hull_leaks:
		var craft: Node3D = leak["craft"]
		var dripping := craft.visible
		if craft == humanoid_crew.craft:
			dripping = dripping and craft.transform.is_equal_approx(humanoid_crew.craft_init_xf) and humanoid_crew.cycle_state(repair_session_age)["mode"] == "repair"
		leak["bead"].visible = dripping
		if dripping:
			_advance_oil(leak, positions)
		else:
			leak["drop"].hide()
			leak["material"].set_shader_parameter("ripple_phase", 3.0)
			leak["material"].set_shader_parameter("incoming_drop", Vector2(16.0, DROP_RADIUS))
			leak["material"].set_shader_parameter("bridges", positions)

func _advance_oil(leak: Dictionary, bridges: Vector3) -> void:
	var flight: float = leak["flight"]
	var time := fposmod(age + float(leak["phase"]), flight + 1.7)
	var oil: ShaderMaterial = leak["material"]
	oil.set_shader_parameter(&"ripple_phase", fposmod(time - flight, flight + 1.7))
	oil.set_shader_parameter(&"bridges", bridges)
	var drop: MeshInstance3D = leak["drop"]
	var falling := time < flight
	var height: float = leak["drip_h"]
	var center := height - DROP_RELEASE - 4.905 * time * time if falling else height
	oil.set_shader_parameter(&"incoming_drop", Vector2(center, DROP_RADIUS))
	var growth := 1.0 if falling else smoothstep(flight + 1.16, flight + 1.7, time)
	drop.visible = growth > 0.001
	if not drop.visible:
		return

	# Pin the meniscus to the mouth while the drop fills. After release the
	# centre follows gravity and the stretched neck contracts into the drop.
	var tension := 1.0 - smoothstep(0.0, 0.12, time) if falling else smoothstep(0.24, 1.0, growth)
	var stretch := lerpf(1.0, DROP_STRETCH, tension)
	if falling and time < 0.6:
		stretch += 0.09 * sin(time * 48.0) * (1.0 - tension) * (1.0 - smoothstep(0.12, 0.6, time))
	var width := growth * (1.0 + 0.1 * tension) / sqrt(stretch)
	drop.scale = Vector3(width, growth * stretch, width)
	drop.position.y = center if falling else height - growth * (DROP_RADIUS * stretch - 0.007)
	var point: Vector3 = leak["holder"].position + drop.position
	drop.material_override.set_shader_parameter(&"station_drop", Vector4(point.x, point.y, point.z, tension))

func _build_bridge_cranes() -> void:
	if bloom != null or architecture.interior != null:
		var tracks := StageArt.fitting(self, "hive_rails", Fittings.rails.bind(false))
		tracks.name = "CraneRunways"
		tracks.material_override = bloom.lining if bloom != null else architecture.interior.lining
	else:
		StageArt.fitting(self, "rails", Fittings.rails).name = "CraneRunways"
	var tread := FleetArt.mesh_for("hangar_crane_trolley", "ground").get_aabb().position.y
	var crane_bases: Array[float] = [96.0, 14.0, 174.0]
	for i in crane_bases.size():
		var bridge := Node3D.new()
		bridge.name = "TravelingBridgeCrane_%d" % i
		bridge.position = Vector3(0.0, 23.4, crane_bases[i])
		add_child(bridge)
		var girder := FleetArt.model("hangar_bridge_girder", "ground")
		if architecture.interior != null:
			girder.get_child(0).material_override = architecture.interior.lining
		girder.name = "BridgeGirder"
		bridge.add_child(girder)
		architecture.dress_bridge(bridge)
		var trolley := FleetArt.model("hangar_crane_trolley", "ground")
		trolley.name = "CraneTrolley"
		trolley.position.y = TROLLEY_RAIL_TOP - tread
		bridge.add_child(trolley)
		var hook := Node3D.new()
		hook.name = "CraneHook"
		trolley.add_child(hook)
		var payload := FleetArt.model("hangar_crane_payload", "ground")
		payload.name = "CranePayload"
		hook.add_child(payload)
		var ropes := StageArt.fitting(trolley, "wire rope", Fittings.ropes)
		ropes.name = "HoistCables"
		if bloom != null:
			bloom.graft_bridge(bridge, trolley, hook)
		if i == 0:
			crane_cam_mount = Node3D.new()
			crane_cam_mount.name = "CraneLoadCamMount"
			# Look down past the spreader at the slung load, leaving the right side open to the launch lane.
			crane_cam_mount.position = Vector3(3.05, -0.25, 5.5)
			crane_cam_mount.basis = Basis.looking_at(Vector3(0.0, -CraneRig.TURBINE_HANG - 0.9, 0.0) - crane_cam_mount.position, Vector3.UP)
			hook.add_child(crane_cam_mount)
		bridge_cranes.append({
			"bridge": bridge, "trolley": trolley, "hook": hook,
			"cables": ropes, "base_z": crane_bases[i], "phase": float(i) * 2.05
		})

static func _exhaust_plume_mesh() -> ArrayMesh:
	if plume_mesh_cache != null:
		return plume_mesh_cache
	var verts := PackedVector3Array()
	var nrms := PackedVector3Array()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	const RINGS := 8
	const SEGS := 16
	var stride := SEGS + 1
	for r in range(RINGS + 1):
		var v := float(r) / float(RINGS)
		var rad := (0.52 + 0.27 * v) * (1.0 - 0.056 * sin(16.0 * v))
		for s in range(stride):
			var u := float(s) / float(SEGS)
			var ang := u * TAU
			var dir := Vector3(cos(ang), sin(ang), -0.038).normalized()
			verts.append(Vector3(cos(ang) * rad, sin(ang) * rad, v))
			nrms.append(dir)
			uvs.append(Vector2(u, v))
	for r in range(RINGS):
		for s in range(SEGS):
			var a := r * stride + s
			var b := a + 1
			var c := a + stride
			var d := c + 1
			idx.append_array(PackedInt32Array([a, b, d, a, d, c]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = nrms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	plume_mesh_cache = ArrayMesh.new()
	plume_mesh_cache.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return plume_mesh_cache

static func engine_streams(id: String, length: float, warm := false, compact := false) -> Node3D:
	var holder := Node3D.new()
	var material := ShaderMaterial.new()
	material.shader = PLUME_SHADER
	material.set_shader_parameter("core_color", Color("#fff3d9") if warm else Color("#daefff"))
	material.set_shader_parameter("plume_color", Color("#f49552") if warm else Color("#4f94e0"))
	var ports := FleetArt.engine_ports(id)
	var radii := FleetArt.engine_radii(id)
	var mesh := _exhaust_plume_mesh()
	for i in ports.size():
		var nozzle := Node3D.new()
		nozzle.position = ports[i]
		holder.add_child(nozzle)
		for layer in (1 if compact else 2):
			var cone := MeshInstance3D.new()
			cone.mesh = mesh
			cone.material_override = material
			var diameter := radii[i] * (2.14 if layer == 0 else 1.32)
			cone.scale = Vector3(diameter, diameter, length * (1.0 if layer == 0 else 0.55))
			cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			nozzle.add_child(cone)
	holder.set_meta("gas", material)
	return holder

static func set_exhaust(holder: Node3D, throttle: float, clock: float) -> void:
	var gas: ShaderMaterial = holder.get_meta("gas")
	gas.set_shader_parameter("thrust", minf(throttle, 1.25))
	gas.set_shader_parameter("flow", clock)
	for nozzle: Node3D in holder.get_children():
		nozzle.scale.z = maxf(throttle, 0.05)

static func create_mach_plume_cluster(nozzles: Array[Vector3], dir_z: Vector3, length: float, width_s: float, warm := false) -> Node3D:
	var holder := Node3D.new()
	var material := ShaderMaterial.new()
	material.shader = MACH_PLUME_SHADER
	material.set_shader_parameter("core_color", Color("#fff5df") if warm else Color("#ebfbff"))
	material.set_shader_parameter("plume_color", Color("#f28b44") if warm else Color("#3b92eb"))
	material.set_shader_parameter("diamond_color", Color("#ffe099") if warm else Color("#ffc978"))
	var mesh := _exhaust_plume_mesh()
	var rot_basis := Basis.looking_at(-dir_z.normalized(), Vector3.UP)
	for p in nozzles:
		var noz := Node3D.new()
		noz.position = p
		noz.basis = rot_basis
		holder.add_child(noz)
		for layer in 2:
			var cone := MeshInstance3D.new()
			cone.mesh = mesh
			cone.material_override = material
			var d := width_s * (1.0 if layer == 0 else 0.62)
			cone.scale = Vector3(d, d, length * (1.0 if layer == 0 else 0.58))
			cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			noz.add_child(cone)
	holder.set_meta("gas", material)
	return holder

func _build_flight_traffic() -> void:
	# Outbound ships wait in the aft launch tunnel behind its blast door; one departs every LAUNCH_SLOT
	# seconds, cycling through every hull that fits the 18m x 9m aperture, and flies out into deep space.
	# Inbound ships glide in from deep space (z = +580..+720m), touch down on dedicated port pads,
	# power down their engines, and STAY PARKED permanently (never disappearing after landing!).
	launch_portal = LaunchPortal.new()
	launch_portal.build()
	add_child(launch_portal)
	if bloom != null or architecture.interior != null:
		for panel: MeshInstance3D in launch_portal.find_children("*", "MeshInstance3D", true, false):
			panel.material_override = bloom.lining if bloom != null else architecture.interior.lining
		launch_portal.tunnel_light.light_color = architecture.port_light
	var specs: Array[Dictionary] = []
	var roster := LAUNCH_ROSTER if architecture.fleet.is_empty() else architecture.fleet
	var inbound := ["delta", "escort"] if architecture.fleet.is_empty() else architecture.fleet
	for i in roster.size():
		specs.append({"mode": "launch", "hull": roster[i], "lane_x": LaunchPortal.LANE_X, "pad_z": 0.0, "period": LAUNCH_SLOT * roster.size(), "offset": LAUNCH_SLOT * i})
	for i in 2:
		specs.append({"mode": "dock", "hull": inbound[i], "lane_x": -6.8, "pad_z": 72.0 + i * 62.0, "period": 24.0, "offset": i * 8.5})
	for i in range(specs.size()):
		var sp: Dictionary = specs[i]
		var craft := FleetArt.model(String(sp["hull"]))
		craft.name = "HangarTraffic_%d" % i
		if i % 2 == 0:
			FleetArt.set_pristine(craft, true)
		var id := String(craft.get_child(0).name)
		var gear := StageArt.landing_gear(craft, id)
		var deck_y := RUNWAY + float(gear.get_meta("height"))
		var hull := FleetArt.mesh_for(id).get_aabb()
		var shadow := StageArt.shadow(self, Vector3.ZERO, Vector2(hull.size.x, hull.size.z) * 0.78)
		shadow.material_override = shadow.material_override.duplicate()
		shadow.hide()
		var plume_root := Node3D.new()
		craft.add_child(plume_root)
		var line_plume := engine_streams(id, 4.4, sp["mode"] == "dock", true)
		plume_root.add_child(line_plume)
		var glow_plume := engine_streams(id, 5.8, sp["mode"] == "dock")
		glow_plume.visible = graphics_quality >= 2
		line_plume.visible = graphics_quality < 2
		plume_root.add_child(glow_plume)

		var glow_light := OmniLight3D.new()
		glow_light.position = Vector3(0.0, 0.15, hull.end.z + 0.46)
		glow_light.light_color = Color("#6be4ff") if sp["mode"] == "launch" else Color("#ffae62")
		glow_light.light_energy = 2.4
		glow_light.omni_range = 24.0
		glow_light.shadow_enabled = false
		glow_light.visible = graphics_quality >= 2
		plume_root.add_child(glow_light)

		craft.visible = false
		add_child(craft)
		var entry := {
			"node": craft,
			"gear": gear,
			"shadow": shadow,
			"plume": plume_root,
			"line_plume": line_plume,
			"glow_plume": glow_plume,
			"glow_light": glow_light,
			"mode": sp["mode"],
			"lane_x": float(sp["lane_x"]),
			"pad_z": float(sp["pad_z"]),
			"deck_y": deck_y,
			"period": float(sp["period"]),
			"offset": float(sp["offset"]),
			"landed": false,
			"hull": hull,
		}
		if sp["mode"] == "launch":
			_plan_launch(entry)
			launch_ships.append(entry)
		else:
			dock_ships.append(entry)
		traffic_ships.append(entry)

# Launch profile (stateless, slot clock `s`): idle in the tunnel with its nose 3m behind the door, roll out
# at LAUNCH_GO with constant acceleration to z = +56 (T1), then a continuous-speed burn out to z = +840 (T2).
func _plan_launch(entry: Dictionary) -> void:
	var hull: AABB = entry["hull"]
	var zc := LaunchPortal.DOOR_Z - 3.0 + hull.position.z  # flying yawed 180 deg: the nose is local -z
	var a1 := 2.0 * (56.0 - zc) / (LAUNCH_T1 * LAUNCH_T1)
	var v1 := a1 * LAUNCH_T1
	entry["stage_z"] = zc
	entry["a1"] = a1
	entry["v1"] = v1
	entry["a2"] = 2.0 * (784.0 - v1 * LAUNCH_T2) / (LAUNCH_T2 * LAUNCH_T2)
	# The door starts closing once the tail is 4m past the door plane.
	var clear_z := LaunchPortal.DOOR_Z + 4.0 + hull.end.z
	entry["door_close"] = LAUNCH_GO + sqrt(2.0 * (clear_z - zc) / a1) + 0.5

## Station-space z of a launch ship `tau` seconds after it starts rolling.
static func launch_z(entry: Dictionary, tau: float) -> float:
	if tau <= 0.0:
		return entry["stage_z"]
	if tau <= LAUNCH_T1:
		return float(entry["stage_z"]) + 0.5 * float(entry["a1"]) * tau * tau
	var t2 := tau - LAUNCH_T1
	return 56.0 + float(entry["v1"]) * t2 + 0.5 * float(entry["a2"]) * t2 * t2

## Slot clock: which roster ship is departing and how far into its LAUNCH_SLOT it is.
func launch_clock() -> Vector2:
	var s_total := maxf(0.0, age - docked_session_start)
	var slot := floorf(s_total / LAUNCH_SLOT)
	return Vector2(fposmod(slot, float(launch_ships.size())), s_total - slot * LAUNCH_SLOT)

func launch_door_amount(entry: Dictionary, s: float) -> float:
	var close := float(entry["door_close"])
	return smoothstep(LAUNCH_DOOR_OPEN.x, LAUNCH_DOOR_OPEN.y, s) * (1.0 - smoothstep(close, close + 3.0, s))

## Launch-lane flight height (ship centre) at station z.
static func launch_lane_y(z: float) -> float:
	return lerpf(LaunchPortal.LANE_Y, -5.5, smoothstep(28.0, 56.0, z)) + smoothstep(235.0, 380.0, z) * 36.0

## Vertical gap between an oriented load box and the departure/arrival lanes' swept envelopes beneath it
## (INF when the box is not over a lane). Pitch and roll allowance: 1m.
func traffic_gap(xf: Transform3D, box: AABB) -> float:
	var lo := Vector3.INF
	var hi := -Vector3.INF
	for i in 8:
		var p := xf * box.get_endpoint(i)
		lo = lo.min(p)
		hi = hi.max(p)
	var gap := INF
	var half_w := 0.0
	var top := 0.0
	for e in launch_ships:
		var h: AABB = e["hull"]
		half_w = maxf(half_w, maxf(-h.position.x, h.end.x))
		top = maxf(top, h.end.y)
	if hi.x > LaunchPortal.LANE_X - half_w and lo.x < LaunchPortal.LANE_X + half_w and lo.z < 240.0:
		gap = minf(gap, lo.y - (launch_lane_y(maxf(lo.z, -146.0)) + top + 1.0))
	for e in dock_ships:
		var h: AABB = e["hull"]
		var hw := maxf(-h.position.x, h.end.x)
		if hi.x > float(e["lane_x"]) - hw and lo.x < float(e["lane_x"]) + hw and hi.z > float(e["pad_z"]) - 2.0:
			gap = minf(gap, lo.y - (-4.2 + h.end.y + 1.0))
	return gap

## Launch-door study: every roster hull fits the tunnel and the opening door, nothing passes a closed leaf,
## the door is shut between departures, and one ship leaves per LAUNCH_SLOT.
func evaluate_launches() -> Dictionary:
	var res := {"ships": launch_ships.size(), "hull_types": 0, "fit_errors": 0, "door_hits": 0, "closed_between": true,
		"max_speed_step": 0.0, "first": ""}
	var types := {}
	for e in launch_ships:
		var h: AABB = e["hull"]
		types[String((e["node"] as Node3D).get_child(0).name)] = true
		var half_w := maxf(-h.position.x, h.end.x)
		var tail := float(e["stage_z"]) - h.end.z
		var fits := half_w < LaunchPortal.HALF_W - 1.0 and h.position.y > -LaunchPortal.HALF_H + 0.5 and h.end.y < LaunchPortal.HALF_H - 0.5
		fits = fits and tail > LaunchPortal.DOOR_Z - LaunchPortal.TUNNEL_DEPTH + 0.2
		if not fits:
			res["fit_errors"] = int(res["fit_errors"]) + 1
			if String(res["first"]).is_empty():
				res["first"] = "%s does not fit" % types.keys()[-1]
		var s := 0.0
		var prev_z := INF
		var prev_v := INF
		while s < LAUNCH_SLOT:
			var z := launch_z(e, s - LAUNCH_GO)
			var door := launch_door_amount(e, s)
			# Any part of the hull inside the door's leaf track must have the aperture open around it.
			if z + (-h.position.z) > LaunchPortal.DOOR_Z - 0.2 and z - h.end.z < LaunchPortal.DOOR_Z + LaunchPortal.LEAF_Z + 0.4:
				if LaunchPortal.clear_half_width(door) < half_w + 0.6:
					res["door_hits"] = int(res["door_hits"]) + 1
					if String(res["first"]).is_empty():
						res["first"] = "%s at s=%.1f door=%.2f" % [types.keys()[-1], s, door]
			if prev_z < INF:
				var v := (z - prev_z) / 0.05
				if prev_v < INF:
					res["max_speed_step"] = maxf(float(res["max_speed_step"]), absf(v - prev_v))
				prev_v = v
			prev_z = z
			s += 0.05
		if launch_door_amount(e, 0.0) > 0.001 or launch_door_amount(e, LAUNCH_SLOT - 0.01) > 0.001 or launch_z(e, LAUNCH_SLOT - LAUNCH_GO) < 800.0:
			res["closed_between"] = false
	res["hull_types"] = types.size()
	return res
static func hangar_scale_for(ship_id: String) -> float:
	if ship_id == "titan":
		return 3.0
	if ship_id == "bastion":
		return 3.2
	return 2.0

# Measured inside the glazing in imported hull coordinates. The two
# Vector4 values locate the top of the seat and the instrument hood's
# rear edge. W is the half-width. Vector2 gives seat drop and hood depth.
const CABIN_FIT := {
	"rook": [Vector4(0, 1.15, -0.23, 0.22), Vector4(0, 0.815, -1.15, 0.425), Vector2(0.415, 0.27)],
	"hawk": [Vector4(0, 0.898, -0.28, 0.202), Vector4(0, 0.662, -1.25, 0.34), Vector2(0.381, 0.422)],
	"emergency": [Vector4(-0.69, 1.036, -0.49, 0.215), Vector4(-0.69, 0.74, -1.22, 0.34), Vector2(0.363, 0.206)],
	"titan": [Vector4(0, 1.515, -2.31, 0.291), Vector4(0, 1.041, -3.0, 0.465), Vector2(0.56, 0.287)],
	"bastion": [Vector4(0, 1.657, 1.48, 0.275), Vector4(0, 1.32, 0.82, 0.64), Vector2(0.34, 0.225)],
}

func set_docked_view(active: bool, ship_id: String = "", primary_level: int = 0) -> void:
	var became_active := active and not docked_view_active
	docked_view_active = active
	if became_active:
		docked_session_start = age
		if had_docked_visit:
			repair_session_age = 0.0
			if humanoid_crew != null:
				humanoid_crew.reset_sequence(reduced_effects)
		had_docked_visit = true
		for entry in traffic_ships:
			entry["landed"] = false
	for entry in traffic_ships:
		var n: Node3D = entry["node"]
		n.visible = active
		if not active:
			entry["shadow"].hide()
	var desired_key := "%s:%d" % [ship_id, primary_level] if (active and not ship_id.is_empty()) else ""
	if desired_key != player_berth_key:
		berth_repair_progress = 0.0
		berth_surface = null
		if not berth_leak.is_empty():
			berth_leak.holder.hide()
			berth_leak.holder.queue_free()
			berth_leak.clear()
		if player_berth_ship != null:
			player_berth_ship.hide()
			player_shadow.hide()
			player_berth_ship.queue_free()
			player_shadow.queue_free()
			player_berth_ship = null
			player_shadow = null
		player_berth_key = desired_key
		player_berth_half_extents = Vector3.ZERO
		if not desired_key.is_empty():
			player_berth_ship = FrontierArt.player_ship(ship_id, primary_level)
			player_berth_ship.name = "PlayerDockedHull"
			var h_scale := hangar_scale_for(ship_id)
			player_berth_ship.scale = Vector3.ONE * h_scale
			var hull_aabb := FleetArt.mesh_for(ship_id, "fleet").get_aabb()
			# The emergency skiff is narrower than the standard carriage.
			# Fit the whole gear uniformly so the round pivots stay circular.
			var gear_box := FleetArt.mesh_for("landing_gear", "ground").get_aabb()
			var fit := minf(1.0, 0.75 * hull_aabb.size.x / gear_box.size.x)
			var gear := StageArt.landing_gear(player_berth_ship, ship_id, fit)
			var height := float(gear.get_meta("height"))
			player_berth_ship.position = Vector3(0.0, RUNWAY + height * h_scale, BERTH_Z)
			var radii := Vector2(minf(11.8, hull_aabb.size.x * h_scale * 0.82), hull_aabb.size.z * h_scale * 0.81)
			player_shadow = StageArt.shadow(self, Vector3(0, RUNWAY, BERTH_Z), radii, 0.74)
			player_berth_ship.rotation.y = PI
			player_berth_half_extents = hull_aabb.size * (0.5 * h_scale)
			for part: MeshInstance3D in player_berth_ship.find_children("*", "MeshInstance3D", true, false):
				if part.material_override == FleetArt.hull_material:
					part.material_override = bay_pilot_equip
				part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			var cabin: Array = CABIN_FIT[ship_id]
			bay_pilot.set_shader_parameter("seat_crown", cabin[0])
			bay_pilot.set_shader_parameter("hood_edge", cabin[1])
			bay_pilot.set_shader_parameter("cabin_size", cabin[2])
			player_berth_ship.get_child(0).material_override = bay_pilot
			add_child(player_berth_ship)
			if workshop != null:
				_fit_berth_leak()
			_configure_player_scar_sites()
			_refresh_player_damage_visuals()
			_retarget_berth_repair_crew(ship_id)
	_update_berth_light()
	if active:
		_advance_traffic()
	_advance_berth_repair(0.0)

func _configure_player_scar_sites() -> void:
	if player_berth_ship == null:
		return
	var primary_mi := player_berth_ship.get_child(0) as MeshInstance3D
	var bounds := primary_mi.mesh.get_aabb()
	var c := bounds.get_center()
	var s := bounds.size * 0.28
	player_scar_material.set_shader_parameter(&"cold", true)
	player_scar_material.set_shader_parameter("strikes", PackedVector4Array([
		Vector4(c.x - s.x * 0.62, c.y + s.y * 0.30, c.z - s.z * 0.22, maxf(1.1, s.length() * 0.32)),
		Vector4(c.x + s.x * 0.58, c.y + s.y * 0.24, c.z + s.z * 0.18, maxf(1.0, s.length() * 0.28)),
		Vector4(c.x + s.x * 0.10, c.y + s.y * 0.42, c.z - s.z * 0.35, maxf(0.95, s.length() * 0.25)),
	]))
	player_scar_material.set_shader_parameter("axes", PackedVector3Array([
		Vector3(-0.72, 0.62, -0.31).normalized(),
		Vector3(0.74, 0.58, 0.34).normalized(),
		Vector3(0.12, 0.94, -0.32).normalized(),
	]))

func set_player_hull_damage(damage_frac: float) -> void:
	var was_welding := is_berth_repair_welding()
	player_damage_fraction = clampf(damage_frac, 0.0, 1.0)
	_refresh_player_damage_visuals()
	if was_welding and player_damage_fraction == 0.0:
		_advance_berth_repair(0.0)

func _refresh_player_damage_visuals() -> void:
	var dmg := player_damage_fraction if (docked_view_active and player_berth_ship != null) else 0.0
	bay_pilot.set_shader_parameter("hull_damage_level", dmg)
	bay_pilot_equip.set_shader_parameter("hull_damage_level", dmg)
	player_scar_material.set_shader_parameter(&"repair_fade", dmg)
	if player_berth_ship != null:
		var hull_mi := player_berth_ship.get_child(0) as MeshInstance3D
		hull_mi.material_overlay = player_scar_material if dmg > 0.003 else null

func _needs_berth_repair() -> bool:
	# Keep welding the last fractional hull point even after the scar has faded.
	return docked_view_active and player_berth_ship != null and player_damage_fraction > 0.0

func is_berth_repair_welding() -> bool:
	return _needs_berth_repair() and berth_surface != null and berth_repair_progress >= WELD_START

func _build_berth_repair_crew() -> void:
	# Dedicated port & starboard tracked welding manipulators + 1 hovering repair drone
	# stationed along the central berth edge (|x| = 18.4m), rolling in immediately when
	# the pilot lands with exterior hull damage!
	var ground_y := FleetArt.mesh_for("hangar_tracked_robot", "ground").get_aabb().position.y
	var arm_len := 4.4
	for side_s: float in [-1.0, 1.0]:
		var tracks := FleetArt.model("hangar_tracked_robot", "ground")
		tracks.name = "BerthRepairBot_%s" % ("Port" if side_s < 0 else "Stbd")
		var standby := Vector3(side_s * 18.4, RUNWAY - ground_y, BERTH_Z + side_s * 1.6)
		tracks.position = standby
		add_child(tracks)
		var sh := StageArt.shadow(self, Vector3(standby.x, RUNWAY, standby.z), Vector2(1.8, 1.97))
		var swivel := StageArt.fitting(tracks, "turntable", Fittings.turntable)
		swivel.position = Service.SWIVEL
		var upper := StageArt.fitting(self, "upper%.1f" % arm_len, Fittings.linkage.bind(arm_len, false))
		var lower := StageArt.fitting(self, "torch%.1f" % arm_len, Fittings.linkage.bind(arm_len, true))
		var task := Service.torch_light(lower, arm_len)
		Service.aim_task(task, Vector3.BACK * (arm_len + WELD_GAP))
		var sparks := Service.weld(-side_s)
		sparks.hide()
		add_child(sparks)
		var lamp := OmniLight3D.new()
		lamp.light_color = Color("#9ee4ff")
		lamp.light_energy = 0.0
		lamp.omni_range = 12.0
		lamp.shadow_enabled = false
		lamp.hide()
		add_child(lamp)
		berth_repair_bots.append({
			"side": side_s, "root": tracks, "turret": swivel, "arm": upper, "torch": lower,
			"task": task,
			"shadow": sh, "sparks": sparks, "light": lamp, "length": arm_len,
			"standby": standby, "work_x": standby.x, "weld_target": standby,
		})

	var drone := StageArt.fitting(self, "inspector", Fittings.drone)
	drone.name = "BerthRepairDrone"
	var drone_standby := Vector3(18.4, RUNWAY + 9.2, BERTH_Z - 5.5)
	drone.position = drone_standby
	var d_sparks := Service.weld(1.0)
	d_sparks.hide()
	add_child(d_sparks)
	var d_lamp := OmniLight3D.new()
	d_lamp.light_color = Color("#8ef2da")
	d_lamp.light_energy = 0.0
	d_lamp.omni_range = 10.0
	d_lamp.shadow_enabled = false
	d_lamp.hide()
	add_child(d_lamp)
	berth_repair_drone = {
		"node": drone, "standby": drone_standby, "sparks": d_sparks, "light": d_lamp,
		"task": Service.task_light(drone, Service.LENS + Vector3.RIGHT * 0.2, 4.8),
		"torch": StageArt.fitting(self, "berth_lance", Fittings.drone_lance),
		"cruise_y": drone_standby.y, "weld_target": drone_standby,
	}
	_advance_berth_repair(0.0)

func _retarget_berth_repair_crew(ship_id: String) -> void:
	var hull_mi := player_berth_ship.get_child(0) as MeshInstance3D
	berth_surface = hull_mi.mesh.generate_triangle_mesh()
	berth_frame = player_berth_ship.transform * hull_mi.transform
	var bounds := hull_mi.mesh.get_aabb()
	var lane: Vector3 = BERTH_SEAMS[ship_id][0]
	var dorsal: Vector2 = BERTH_SEAMS[ship_id][1]
	for entry in berth_repair_bots:
		# The parked ship faces aft, so its local +X is the port robot's side.
		var side: float = entry.side
		entry.probe = Vector3(bounds.position.x - 1.0 if side > 0 else bounds.end.x + 1.0, lane.x, lane.y)
		entry.stroke = lane.z
		entry.direction = Vector3.RIGHT * side
		entry.work_x = side * minf(17.8, player_berth_half_extents.x + 5.5)
	berth_repair_drone.probe = Vector3(dorsal.x, bounds.end.y + 1.0, dorsal.y)
	berth_repair_drone.stroke = 0.4 / berth_frame.basis.z.length()
	berth_repair_drone.direction = Vector3.DOWN
	berth_repair_drone.cruise_y = maxf(berth_repair_drone.standby.y, (berth_frame * bounds).end.y + 1.8)

func _follow_seam(tool: Dictionary, phase: float) -> void:
	var probe: Vector3 = tool.probe + Vector3.BACK * (tool.stroke * sin(phase))
	var hit := berth_surface.intersect_ray(probe, tool.direction)
	if hit.is_empty():
		push_error("Missing weld surface on %s at %s" % [player_berth_key, probe])
		berth_surface = null
		return
	tool.weld_target = berth_frame * Vector3(hit.position)

func _advance_berth_repair(delta: float) -> void:
	if berth_repair_bots.is_empty():
		return
	var needs_repair := _needs_berth_repair() and berth_surface != null
	berth_repair_progress = move_toward(berth_repair_progress, 1.0 if needs_repair else 0.0, delta * (0.90 if needs_repair else 0.65))
	var u := smoothstep(0.0, WELD_START, berth_repair_progress)
	if u > 0.0 and berth_surface != null:
		for i in berth_repair_bots.size():
			_follow_seam(berth_repair_bots[i], age * 1.45 + i * 2.1)
			if berth_surface == null:
				break
		if berth_surface != null:
			_follow_seam(berth_repair_drone, age * 1.1)
	var active_weld := is_berth_repair_welding()

	for i in berth_repair_bots.size():
		var bot := berth_repair_bots[i]
		var side_s: float = bot["side"]
		var tracks: Node3D = bot["root"]
		var swivel: Node3D = bot["turret"]
		var upper: Node3D = bot["arm"]
		var lower: Node3D = bot["torch"]
		var sh: Node3D = bot["shadow"]
		var sparks: MultiMeshInstance3D = bot["sparks"]
		var lamp: OmniLight3D = bot["light"]
		var length: float = bot["length"]

		var contact: Vector3 = bot.weld_target
		var work := Vector3(bot.work_x, bot.standby.y, contact.z)
		tracks.position = (bot.standby as Vector3).lerp(work, u)
		tracks.rotation.y = lerp_angle(0.0, -side_s * PI * 0.5, u)
		sh.position = Vector3(tracks.position.x, RUNWAY + 0.02, tracks.position.z)

		var shoulder := tracks.transform * (Service.SWIVEL + Service.SHOULDER)
		var stowed_tip := shoulder + Vector3(-side_s * 1.35, 1.25, -1.10)
		var target := stowed_tip.lerp(contact, smoothstep(0.35, WELD_START, berth_repair_progress))
		var ray := target - shoulder
		var axis := ray.normalized()
		swivel.rotation.y = atan2(-axis.x, -axis.z) - tracks.rotation.y
		# Solve to the metal with the arc as a virtual extension of the lower
		# link. The rigid copper tip stops WELD_GAP short along its own axis.
		var reach := ray.length()
		var along_ray := (reach * reach - WELD_GAP * (2.0 * length + WELD_GAP)) / (2.0 * reach)
		var offset := sqrt(maxf(0.0, length * length - along_ray * along_ray))
		var up := Vector3.UP.slide(axis).normalized()
		var elbow := shoulder + axis * along_ray + up * offset
		var normal := up.cross(axis).normalized()
		for part: Node3D in [upper, lower]:
			var origin := shoulder if part == upper else elbow
			var to := elbow if part == upper else target
			var along := (to - origin).normalized()
			part.transform = Transform3D(Basis(normal, along.cross(normal), along), origin)

		bot["task"].visible = active_weld and graphics_quality == 2
		if active_weld and not reduced_effects:
			sparks.position = contact
			lamp.position = target + Vector3(side_s * 0.25, 0.18, 0.0)
			lamp.visible = true
			Service.advance_weld(sparks, lamp, age * 1.3 + float(i) * 0.57, false)
		else:
			sparks.hide()
			lamp.hide()
			lamp.light_energy = 0.0

	if not berth_repair_drone.is_empty():
		var d_node := berth_repair_drone["node"] as Node3D
		var d_sparks := berth_repair_drone["sparks"] as MultiMeshInstance3D
		var d_lamp := berth_repair_drone["light"] as OmniLight3D
		var d_tip: Vector3 = berth_repair_drone.weld_target
		var standby: Vector3 = berth_repair_drone.standby
		var hover_p := standby.lerp(d_tip, smoothstep(0.2, 0.68, berth_repair_progress))
		# Rise clear of the Titan's upper nacelles before crossing the wing.
		hover_p.y = lerpf(standby.y, berth_repair_drone.cruise_y, smoothstep(0.0, 0.22, berth_repair_progress))
		hover_p.y = lerpf(hover_p.y, d_tip.y + 2.35, smoothstep(0.6, WELD_START, berth_repair_progress))
		var orbit := Vector3(cos(age * 1.3) * 0.36 * u, sin(age * 2.2) * 0.14, sin(age * 1.1) * 0.18 * u)
		d_node.position = hover_p + orbit
		d_node.rotation = Vector3(orbit.z * 0.06, sin(age * 0.8) * 0.35, -orbit.x * 0.06)
		var lance: MeshInstance3D = berth_repair_drone.torch
		var extension := smoothstep(0.64, WELD_START, berth_repair_progress)
		lance.visible = extension > 0.0
		if lance.visible:
			var mount := d_node.transform * Service.LENS
			var axis := mount.direction_to(d_tip)
			var stroke := (mount.distance_to(d_tip) - WELD_GAP) * extension
			var frame := IndustrialArt._frame(axis)
			frame.z *= stroke / Fittings.LANCE_LENGTH
			lance.transform = Transform3D(frame, mount)
		var task: SpotLight3D = berth_repair_drone["task"]
		task.visible = active_weld and graphics_quality == 2
		if active_weld:
			Service.aim_task(task, d_node.transform.affine_inverse() * d_tip)
		if active_weld and not reduced_effects:
			d_sparks.position = d_tip
			d_lamp.position = d_tip + Vector3(0.0, 0.25, 0.0)
			d_lamp.visible = true
			Service.advance_weld(d_sparks, d_lamp, age * 1.45 + 0.35, false)
		else:
			d_sparks.hide()
			d_lamp.hide()
			d_lamp.light_energy = 0.0

func berth_camera_transform() -> Transform3D:
	# Frame the hull and landing pads together at the default field of view.
	# Stay inside the nearest repair slip even alongside the largest hull.
	var focus := player_berth_ship.position
	focus.y -= (focus.y - RUNWAY) * 0.42
	var radius := Vector2(player_berth_half_extents.x, player_berth_half_extents.z).length()
	# The narrow skiff has similar cabin and leg height to the wider ships.
	var eye := focus + Vector3(0.77, 0.47, 1.0).normalized() * maxf(12.55, 1.90 * radius)
	eye.x = minf(17.5, eye.x)
	return Transform3D(Basis.looking_at(focus - eye), eye)

func get_crane_load_camera_transform(look_offset: Vector2 = Vector2.ZERO) -> Transform3D:
	if crane_cam_mount == null:
		return global_transform
	var base := crane_cam_mount.global_transform
	base.basis = Basis(global_basis.y, look_offset.x) * base.basis
	base.basis = base.basis * Basis(Vector3.RIGHT, look_offset.y)
	return base

func _advance_traffic() -> void:
	var clock := launch_clock()
	var departing := int(clock.x)
	var s := clock.y
	var door := 0.0
	if launch_portal != null:
		if docked_view_active and departing < launch_ships.size():
			var entry: Dictionary = launch_ships[departing]
			door = launch_door_amount(entry, s)
			var close := float(entry["door_close"])
			var moving := (s > LAUNCH_DOOR_OPEN.x and s < LAUNCH_DOOR_OPEN.y) or (s > close and s < close + 3.0)
			launch_portal.set_open(door, age, moving and not reduced_effects)
		else:
			launch_portal.set_open(0.0, age, false)
	for entry in traffic_ships:
		var craft: Node3D = entry["node"]
		if not docked_view_active:
			craft.visible = false
			continue
		craft.visible = true
		var gear: Node3D = entry["gear"]
		var plume: Node3D = entry["plume"]
		var glow_light: OmniLight3D = entry["glow_light"]
		var lane_x: float = entry["lane_x"]
		var pad_z: float = entry["pad_z"]
		var deck_y: float = entry["deck_y"]
		var throttle := 0.0
		var extension := 0.0
		if entry["mode"] == "launch":
			# Only the ship whose slot is running is out of the hangar's hidden store; it idles in the closed
			# launch tunnel, rolls out as the door parts and burns out to deep space (z -> +840m).
			var tau := s - LAUNCH_GO
			var z_now := launch_z(entry, tau)
			craft.visible = launch_ships.find(entry) == departing and z_now < 800.0
			var descend := smoothstep(28.0, 56.0, z_now)
			var outside := smoothstep(235.0, 380.0, z_now)
			craft.position = Vector3(lane_x + outside * 34.0, lerpf(LaunchPortal.LANE_Y, -5.5, descend) + outside * 36.0, z_now)
			craft.rotation = Vector3(-0.21 * sin(descend * PI) + outside * 0.16, PI + outside * 0.18, -outside * 0.22)
			plume.visible = craft.visible and z_now < 780.0
			throttle = 0.32 + 0.65 * smoothstep(0.0, 2.0, tau) + 0.31 * smoothstep(LAUNCH_T1, LAUNCH_T1 + 5.0, tau) + 0.04 * sin(age * 5.0)
		else:
			# Inbound docking ship arrives from deep space (z = +620m), flares onto its port landing pad,
			# shuts down engines, and STAYS PARKED PERMANENTLY (never disappearing after landing!).
			var local_t: float = (age - docked_session_start) - float(entry["offset"])
			if local_t < 0.0:
				# Waiting far out in deep space on approach vector before entering portal
				craft.position = Vector3(lane_x - 24.0, 22.0, 620.0 - local_t * 18.0)
				craft.rotation = Vector3(-0.06, -0.18, 0.32)
				plume.visible = false
			elif local_t < 11.5:
				var u := local_t / 11.5
				var ease_in := 1.0 - pow(1.0 - u, 1.85)
				var z_now := lerpf(620.0, pad_z + 24.0, ease_in)
				var outside := smoothstep(235.0, 380.0, z_now)
				craft.position = Vector3(lane_x - outside * 24.0, -4.2 + outside * 26.0, z_now)
				craft.rotation = Vector3(lerpf(-0.06, 0.08, u), -outside * 0.18, outside * 0.34)
				extension = smoothstep(0.66, 0.96, u)
				plume.visible = true
				throttle = lerpf(0.86, 0.52, u)
			elif local_t < 16.0:
				var u := smoothstep(0.0, 1.0, (local_t - 11.5) / 4.5)
				craft.position = Vector3(lane_x, lerpf(-4.2, deck_y + 1.2, u), lerpf(pad_z + 24.0, pad_z, u))
				craft.rotation = Vector3(lerpf(0.08, 0.02, u), 0.0, sin(u * PI) * 0.04)
				extension = 1.0
				plume.visible = true
				throttle = lerpf(0.52, 0.25, u)
			elif local_t < 18.5:
				var u := smoothstep(0.0, 1.0, (local_t - 16.0) / 2.5)
				craft.position = Vector3(lane_x, lerpf(deck_y + 1.2, deck_y, u), pad_z)
				craft.rotation = Vector3(lerpf(0.02, 0.0, u), 0.0, 0.0)
				extension = 1.0
				plume.visible = u < 0.99
				throttle = 0.25 * (1.0 - u)
			else:
				entry["landed"] = true
				craft.position = Vector3(lane_x, deck_y, pad_z)
				craft.rotation = Vector3.ZERO
				extension = 1.0
				plume.visible = false
		var clearance := craft.position.y - deck_y
		StageArt.gear_extension(gear, extension, clearance)
		var footprint: MeshInstance3D = entry["shadow"]
		footprint.visible = clearance < 6.0
		if footprint.visible:
			footprint.position = Vector3(craft.position.x, RUNWAY + 0.026, craft.position.z)
			var contact := footprint.material_override as ShaderMaterial
			contact.set_shader_parameter("density", 0.71 * (1.0 - smoothstep(0.0, 6.0, clearance)))
		craft.get_child(0).set_instance_shader_parameter("parked", not plume.visible)
		if plume.visible:
			set_exhaust(entry["glow_plume"] if graphics_quality >= 2 else entry["line_plume"], throttle, age if not reduced_effects else 0.0)
		glow_light.light_energy = 1.48 * throttle
		glow_light.visible = graphics_quality >= 2 and plume.visible

func check_motion_clearances() -> Dictionary:
	var min_crane_gap := INF
	for i in range(bridge_cranes.size()):
		for j in range(i + 1, bridge_cranes.size()):
			var zi := (bridge_cranes[i]["bridge"] as Node3D).position.z
			var zj := (bridge_cranes[j]["bridge"] as Node3D).position.z
			min_crane_gap = minf(min_crane_gap, absf(zi - zj) - 5.8)

	var min_hook_clearance := INF
	for crane in bridge_cranes:
		var bridge: Node3D = crane["bridge"]
		var trolley: Node3D = crane["trolley"]
		var hook: Node3D = crane["hook"]
		var payload_drop := float(crane.get("payload_drop", 0.0))
		var load_pos := Vector3(trolley.position.x, bridge.position.y + trolley.position.y + hook.position.y - 0.8 - payload_drop, bridge.position.z)
		for tr in traffic_ships:
			var ship_node: Node3D = tr["node"]
			if ship_node.visible:
				min_hook_clearance = minf(min_hook_clearance, load_pos.distance_to(ship_node.position) - 5.5)
		if player_berth_ship != null and player_berth_ship.visible:
			# Only loads over the berth's footprint can meet the docked ship.
			var over_berth := absf(load_pos.x - player_berth_ship.position.x) < player_berth_half_extents.x + 4.0 and absf(load_pos.z - player_berth_ship.position.z) < player_berth_half_extents.z + 4.0
			if over_berth:
				min_hook_clearance = minf(min_hook_clearance, (load_pos.y - 1.6) - (player_berth_ship.position.y + player_berth_half_extents.y))

	var min_berth_traffic_gap := INF
	var min_bay_wingtip_gap := INF
	if player_berth_ship != null and player_berth_ship.visible:
		# Repair platforms start at |x| = 36.5 - 13.0 = 23.5m
		min_bay_wingtip_gap = 23.5 - player_berth_half_extents.x
		var berth_top_y := player_berth_ship.position.y + player_berth_half_extents.y
		for tr in traffic_ships:
			var ship_node: Node3D = tr["node"]
			if ship_node.visible:
				var dy_sep := (ship_node.position.y - 1.5) - berth_top_y
				var dz_sep := absf(ship_node.position.z - player_berth_ship.position.z) - (player_berth_half_extents.z + 6.0)
				min_berth_traffic_gap = minf(min_berth_traffic_gap, maxf(dy_sep, dz_sep))

	var min_robot_clearance := INF
	var min_platform_margin := INF
	for bot in repair_robots:
		var slip: Node3D = bot["slip"]
		var tracks: Node3D = bot["root"]
		var cart: Vector3 = slip.get_meta("cart")
		var half: Vector2 = slip.get_meta("cart_half")
		# The two longer modules sit abreast, the shorter ones further aft.
		var gap_x := absf(tracks.position.x - cart.x) - half.x - 1.25
		var gap_z := absf(tracks.position.z - cart.z) - half.y - 1.45
		min_robot_clearance = minf(min_robot_clearance, maxf(gap_x, gap_z))
		# Check both actual banked section bounds, the cart and the moving base.
		var extent_x := maxf(absf(tracks.position.x) + 1.25, absf(cart.x) + half.x)
		var extent_z := maxf(absf(tracks.position.z) + 1.45, absf(cart.z) + half.y)
		for key in ["body_box", "panel_box"]:
			var bounds: AABB = slip.get_meta(key)
			extent_x = maxf(extent_x, maxf(-bounds.position.x, bounds.end.x))
			extent_z = maxf(extent_z, maxf(-bounds.position.z, bounds.end.z))
		min_platform_margin = minf(min_platform_margin, minf(13.7 - extent_x, 17.2 - extent_z))

	return {
		"min_crane_gap": min_crane_gap,
		"min_hook_clearance": min_hook_clearance,
		"min_berth_traffic_gap": min_berth_traffic_gap,
		"min_bay_wingtip_gap": min_bay_wingtip_gap,
		"min_robot_clearance": min_robot_clearance,
		"min_platform_margin": min_platform_margin
	}

func advance(delta: float) -> void:
	age += delta
	if architecture.district != null:
		architecture.district.advance(age, reduced_effects)
	if bloom != null:
		bloom.skin.set_shader_parameter(&"tide", age)
		bloom.skin.set_shader_parameter(&"flex", 0.32 if reduced_effects else 1.0)
	repair_session_age += delta
	for lift in lifts:
		lift.apply(age)
	for s_lift in scissor_lifts:
		var sl_node: Node3D = s_lift["node"]
		var sl_p: float = s_lift["phase"]
		var lift_height := 0.5 + 0.5 * sin(age * 0.42 + sl_p)
		var surface := sl_node.get_child(0) as MeshInstance3D
		if surface.mesh.get_blend_shape_count() > 0:
			surface.set_blend_shape_value(0, lift_height)
		if s_lift.has("rider"):
			s_lift["rider"].position.y = lerpf(2.4, 3.5, lift_height)
	for shuttle in crane_shuttles:
		shuttle.apply(age)
	for crane in bridge_cranes:
		if crane.has("shuttled"):
			continue
		var p: float = crane["phase"]
		var bridge: Node3D = crane["bridge"]
		var trolley: Node3D = crane["trolley"]
		var hook: Node3D = crane["hook"]
		bridge.position.z = float(crane["base_z"]) + sin(age * 0.24 + p) * 21.0
		trolley.position.x = sin(age * 0.38 + p * 1.3) * 26.0
		hook.position.y = -5.87 + float(crane.get("hook_raise", 0.0)) + sin(age * 0.62 + p * 0.8) * 1.35
		var cables: MeshInstance3D = crane["cables"]
		cables.position.y = hook.position.y + HOIST_PICKUP
		cables.scale.y = -cables.position.y
	for bot in repair_robots:
		Service.advance_arm(bot, age)
	_advance_berth_repair(delta)
	for dr in repair_drones:
		Service.advance_inspector(dr, age, reduced_effects)
	if docked_view_active:
		_advance_traffic()
	for i in range(radar_domes.size()):
		radar_domes[i].rotation.y = age * (0.55 + i * 0.07)
	for i in range(marine_radars.size()):
		marine_radars[i].rotation.y = age * (1.0 if i % 2 == 0 else -0.7) + i
	for i in range(gun_heads.size()):
		if architecture.shell == Architecture.Shell.RING:
			gun_heads[i].rotation = Vector3(0.85 + sin(age * 0.35 + i) * 0.25, sin(age * 0.25 + i) * 0.8, 0)
		else:
			var flank := signf(gun_heads[i].position.x)
			gun_heads[i].rotation = Vector3(-0.23 + 0.11 * sin(age * 0.31 + i), flank * (0.52 + 0.42 * sin(age * 0.2 + i)), 0)
	for arc in weld_arcs:
		Service.advance_weld(arc["sparks"], arc["light"], age + float(arc["phase"]), reduced_effects)
	if humanoid_crew != null:
		humanoid_crew.advance_to(repair_session_age, reduced_effects)
	elif humanoid_arm != null:
		humanoid_arm.rotation = Vector3(-0.052 + sin(age * 1.8) * 0.04, sin(age * 0.72) * 0.16, 0.0)
	if hangar_voyagers != null:
		hangar_voyagers.advance(delta, age, reduced_effects)
	if graphics_quality >= 2:
		_update_oil_and_reflections()
		for b_i in range(runway_beacons.size()):
			var wave := 0.5 + 0.5 * sin(age * 4.2 - float(b_i % 5) * 0.85)
			runway_beacons[b_i].light_energy = 1.05 + 1.65 * wave * wave
