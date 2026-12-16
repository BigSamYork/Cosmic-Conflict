class_name CraneResupply
extends RefCounted

## Stateless crane-1 resupply choreography for the Astra Hangar humanoid repair pad (Port bay 3).
## Crane 1 parks its turbine beside the supply crate on Stbd bay 3, opens the crate and carries the
## severed hull section, the main hull half and three part bundles across the hangar, then re-lids the
## crate and re-hooks its turbine. Everything is a pure function of the window clock `c` (seconds).

const CRUISE_Y := 9.0          # station-space hook height while traversing (loads clear every pad fitting)
const HOOK_BASE_Y := 25.01     # bridge (23.4) + trolley (1.61): hook.position.y = world_y - HOOK_BASE_Y
const REACH_X := 36.8          # trolley centre limit inside the end trucks (39.4m truck face - 2.54m half width)
const ZONE_Z := Vector2(-19.0, 39.5)  # bridge-centre z range between the runway end and the z=44/52 gantries
const TRAVEL_X_SPEED := 3.0
const TRAVEL_Z_SPEED := 2.6
const HOIST_SPEED := 2.4
const DWELL := 2.6
const SPREADER_DROP := 1.25    # hook -> spreader frame
const RETURN_BLEND := 18.0

var station: StationHangar
var crew: HumanoidCrew
var crane: Dictionary
var crate: SupplyCrate
var turbine: Node3D
var turbine_rest := Transform3D.IDENTITY
var keys: Array[Dictionary] = []     # {"t", "p": Vector3 (x, hook_y, z) station space}
var loads: Array[Dictionary] = []
var duration := 0.0
var lid_open := Vector2.ZERO         # open window [t0, t1]
var lid_close := Vector2.ZERO
var turbine_off := 0.0
var turbine_on := 0.0
var turbine_yaw_window := Vector2.ZERO
var hook_block: Node3D
var spreader: Array[MeshInstance3D] = []
var legs: Array[MeshInstance3D] = []

func setup(p_station: StationHangar, p_crew: HumanoidCrew, p_crate: SupplyCrate) -> void:
	station = p_station
	crew = p_crew
	crate = p_crate
	crane = station.bridge_cranes[1]
	turbine = (crane["hook"] as Node3D).get_node("CranePayload")
	_build_rigging()

func _build_rigging() -> void:
	var hook: Node3D = crane["hook"]
	hook_block = Node3D.new()
	hook_block.name = "ResupplyHookBlock"
	var kit := IndustrialArt.new()
	kit.box(Vector3(0.0, -0.45, 0.0), Vector3(0.82, 0.9, 0.46), IndustrialArt.SAFETY, 0.04)
	for sx: float in [-0.22, 0.22]:
		kit.rod(Vector3(sx, -0.1, -0.26), Vector3(sx, -0.1, 0.26), 0.2, IndustrialArt.IRON, IndustrialArt.STEEL, 14)
	kit.rod(Vector3(0.0, -0.9, 0.0), Vector3(0.0, -1.15, 0.0), 0.07, IndustrialArt.ALLOY)
	kit.hoop(Vector3(0.0, -1.25, 0.0), Vector3.FORWARD, 0.16, 0.05, IndustrialArt.IRON)
	hook_block.add_child(kit.instance(FleetArt.scenery))
	hook_block.hide()
	hook.add_child(hook_block)
	var steel := StandardMaterial3D.new()
	steel.albedo_color = Color("#c88f2c")
	steel.roughness = 0.5
	steel.metallic = 0.4
	for i in 4:
		var beam := MeshInstance3D.new()
		beam.mesh = BoxMesh.new()
		beam.material_override = steel
		beam.hide()
		station.add_child(beam)
		spreader.append(beam)
	var wire := StandardMaterial3D.new()
	wire.albedo_color = Color("#2b2f33")
	wire.roughness = 0.45
	wire.metallic = 0.7
	var leg_mesh := CylinderMesh.new()
	leg_mesh.top_radius = 0.028
	leg_mesh.bottom_radius = 0.028
	leg_mesh.height = 1.0
	leg_mesh.radial_segments = 6
	for i in 8:
		var leg := MeshInstance3D.new()
		leg.mesh = leg_mesh
		leg.material_override = wire
		leg.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		leg.hide()
		station.add_child(leg)
		legs.append(leg)

## Loads are dictionaries: {"name", "members": [{"node", "rel": Transform3D}], "space": Node3D (members' parent),
## "pick": Transform3D, "drop": Transform3D (station space group frames), "box": AABB (group-local bounds),
## "sling": float}. Order of the array is the delivery order.
func plan(p_loads: Array[Dictionary], p_turbine_rest: Transform3D) -> void:
	loads = p_loads
	turbine_rest = p_turbine_rest
	keys.clear()
	var cur := Vector3(0.0, CRUISE_Y, crate.position.z)  # placeholder start, replaced by the live sine pose
	keys.append({"t": 0.0, "p": cur, "dynamic": true})
	var t := 0.0
	# 1. Park the turbine on the deck beside the crate (rotating it a quarter turn on the swivel).
	var rest_hook := turbine_rest.origin  # payload origin is the hook point (its base sits 2.22m below)
	t = _travel(t, rest_hook.x, rest_hook.z, maxf(CRUISE_Y, 14.0), 16.0)
	turbine_yaw_window = Vector2(0.0, t)
	t = _hoist(t, rest_hook.y)
	t = _dwell(t)
	turbine_off = t - DWELL * 0.5
	t = _hoist(t, CRUISE_Y)
	lid_open = Vector2(turbine_off + 0.6, turbine_off + 8.0)
	t = maxf(t, lid_open.y - 2.0)
	# 2. Each load: pick from the crate, carry across, set down.
	for L in loads:
		var pick_hook := _hook_for(L, L["pick"])
		var drop_hook := _hook_for(L, L["drop"])
		t = _travel(t, pick_hook.x, pick_hook.z, CRUISE_Y)
		t = _hoist(t, pick_hook.y)
		t = _dwell(t)
		L["t_attach"] = t - DWELL * 0.5
		t = _hoist(t, CRUISE_Y)
		var t_travel0 := t
		t = _travel(t, drop_hook.x, drop_hook.z, CRUISE_Y)
		L["rot"] = Vector2(t_travel0, t)
		if L.has("wait_until"):
			t = maxf(t, float(L["wait_until"]))
			_hold(t)
		t = _hoist(t, drop_hook.y)
		t = _dwell(t)
		L["t_release"] = t - DWELL * 0.5
		if L.has("on_release"):
			(L["on_release"] as Callable).call(L, float(L["t_release"]))
		t = _hoist(t, CRUISE_Y)
	# Close once the last load is halfway across the hangar, well clear of the lid's swing.
	var last_rot: Vector2 = loads[loads.size() - 1]["rot"]
	var close0 := (last_rot.x + last_rot.y) * 0.5
	lid_close = Vector2(close0, close0 + 8.0)
	# 3. Re-hook the turbine and return to the overhead patrol.
	t = maxf(t, lid_close.x)
	t = _travel(t, rest_hook.x, rest_hook.z, CRUISE_Y)
	t = _hoist(t, rest_hook.y)
	t = _dwell(t)
	turbine_on = t - DWELL * 0.5
	t = _hoist(t, 14.0)
	duration = t + RETURN_BLEND

# The hook hangs plumb above the load's centre of mass (bounds centre), `sling` above its top.
func _hook_for(L: Dictionary, frame: Transform3D) -> Vector3:
	var box: AABB = L["box"]
	return frame * box.get_center() + Vector3.UP * (box.size.y * 0.5 + float(L["sling"]))

func _last() -> Vector3:
	return keys[keys.size() - 1]["p"]

func _travel(t: float, x: float, z: float, y: float, min_time: float = 3.0) -> float:
	var a := _last()
	var x_c := clampf(x, -REACH_X, REACH_X)
	var z_c := clampf(z, ZONE_Z.x, ZONE_Z.y)
	var dur := maxf(min_time, maxf(absf(x_c - a.x) / TRAVEL_X_SPEED, absf(z_c - a.z) / TRAVEL_Z_SPEED))
	dur = maxf(dur, absf(y - a.y) / HOIST_SPEED)
	keys.append({"t": t + dur, "p": Vector3(x_c, y, z_c)})
	return t + dur

func _hoist(t: float, y: float) -> float:
	var a := _last()
	var dur := maxf(2.0, absf(y - a.y) / HOIST_SPEED)
	keys.append({"t": t + dur, "p": Vector3(a.x, y, a.z)})
	return t + dur

func _dwell(t: float) -> float:
	keys.append({"t": t + DWELL, "p": _last()})
	return t + DWELL

func _hold(t: float) -> void:
	keys.append({"t": t, "p": _last()})

## Live sine patrol pose of crane 1 at station age `a`: (trolley x, hook world y, bridge z).
func sine_pose(a: float) -> Vector3:
	var p: float = crane["phase"]
	var z := float(crane["base_z"]) + sin(a * 0.24 + p) * 21.0
	var x := sin(a * 0.38 + p * 1.3) * 26.0
	var hy := -5.87 + sin(a * 0.62 + p * 0.8) * 1.35
	return Vector3(x, hy + HOOK_BASE_Y, z)

func hook_at(c: float, age_at_window_start: float) -> Vector3:
	if c <= 0.0:
		return sine_pose(age_at_window_start + c)
	var start := sine_pose(age_at_window_start)
	for i in range(1, keys.size()):
		var k1: Dictionary = keys[i]
		if c <= float(k1["t"]):
			var k0: Dictionary = keys[i - 1]
			var p0: Vector3 = start if k0.has("dynamic") else (k0["p"] as Vector3)
			var p1: Vector3 = k1["p"]
			var span := maxf(0.0001, float(k1["t"]) - float(k0["t"]))
			var u := smoothstep(0.0, 1.0, (c - float(k0["t"])) / span)
			return p0.lerp(p1, u)
	var last: Vector3 = keys[keys.size() - 1]["p"]
	var t_last: float = keys[keys.size() - 1]["t"]
	return last.lerp(sine_pose(age_at_window_start + c), smoothstep(t_last, t_last + RETURN_BLEND, c))

## Group frame of load `L` in station space at window clock `c`.
func load_frame(L: Dictionary, c: float, hook: Vector3) -> Transform3D:
	if c < float(L["t_attach"]):
		return L["pick"]
	if c >= float(L["t_release"]):
		return L["drop"]
	var pick: Transform3D = L["pick"]
	var drop: Transform3D = L["drop"]
	var rot: Vector2 = L["rot"]
	var q := pick.basis.get_rotation_quaternion().slerp(drop.basis.get_rotation_quaternion(), smoothstep(rot.x, rot.y, c))
	var b := Basis(q)
	var box: AABB = L["box"]
	return Transform3D(b, hook - Vector3.UP * (box.size.y * 0.5 + float(L["sling"])) - b * box.get_center())

func carried_load(c: float) -> Dictionary:
	for L in loads:
		if c >= float(L["t_attach"]) and c < float(L["t_release"]):
			return L
	return {}

## Apply the crane, crate lid, turbine and rigging for window clock `c`; returns the hook position.
func apply(c: float, age_at_window_start: float) -> Vector3:
	var hook_p := hook_at(c, age_at_window_start)
	var bridge: Node3D = crane["bridge"]
	var trolley: Node3D = crane["trolley"]
	var hook: Node3D = crane["hook"]
	bridge.position.z = hook_p.z
	trolley.position.x = hook_p.x
	hook.position.y = hook_p.y - HOOK_BASE_Y
	var cables: MeshInstance3D = crane["cables"]
	cables.position.y = hook.position.y + StationHangar.HOIST_PICKUP
	cables.scale.y = -cables.position.y
	var lid := smoothstep(lid_open.x, lid_open.y, c) * (1.0 - smoothstep(lid_close.x, lid_close.y, c))
	crate.set_lid_open(lid)
	# Turbine: swivelled a quarter turn on the way down, parked on the deck, re-hooked at the end.
	var parked := c >= turbine_off and c < turbine_on
	var hook_xf := Transform3D(Basis.IDENTITY, hook_p)
	if parked:
		turbine.transform = hook_xf.affine_inverse() * turbine_rest
	else:
		var yaw := turbine_rest.basis.get_euler().y * (smoothstep(turbine_yaw_window.x, turbine_yaw_window.y, c) if c < turbine_off else 1.0 - smoothstep(turbine_on, turbine_on + 6.0, c))
		turbine.transform = Transform3D(Basis(Vector3.UP, yaw), Vector3.ZERO)
	hook_block.visible = parked
	_apply_rigging(carried_load(c), c, hook_p)
	return hook_p

func rest() -> void:
	crate.set_lid_open(0.0)
	turbine.transform = Transform3D.IDENTITY
	hook_block.hide()
	_apply_rigging({}, 0.0, Vector3.ZERO)

func _apply_rigging(L: Dictionary, c: float, hook_p: Vector3) -> void:
	for m in spreader:
		m.visible = not L.is_empty()
	for m in legs:
		m.visible = not L.is_empty()
	if L.is_empty():
		return
	var frame := load_frame(L, c, hook_p)
	var box: AABB = L["box"]
	var hx := maxf(0.25, box.size.x * 0.34)
	var hz := maxf(0.25, box.size.z * 0.34)
	var yaw_b := Basis(Vector3.UP, frame.basis.get_euler().y)
	var sp_c := hook_p + Vector3.DOWN * (SPREADER_DROP + 0.95)
	var corners: Array[Vector3] = []
	for sx: float in [-1.0, 1.0]:
		for sz: float in [-1.0, 1.0]:
			corners.append(sp_c + yaw_b * Vector3(sx * hx, 0.0, sz * hz))
	# H-frame: two long beams and two cross beams.
	var beam_defs := [[corners[0], corners[1]], [corners[2], corners[3]], [corners[0], corners[2]], [corners[1], corners[3]]]
	for i in 4:
		var a: Vector3 = beam_defs[i][0]
		var b: Vector3 = beam_defs[i][1]
		(spreader[i].mesh as BoxMesh).size = Vector3(0.22, 0.26, a.distance_to(b) + 0.22)
		spreader[i].transform = Transform3D(Basis.looking_at(b - a, Vector3.UP), (a + b) * 0.5)
	var top_y := box.end.y
	for i in 4:
		var corner := corners[i]
		_leg(legs[i], hook_p + Vector3.DOWN * 1.25, corner)
		var local := frame.affine_inverse() * corner
		var anchor := frame * Vector3(clampf(local.x, box.position.x, box.end.x), top_y, clampf(local.z, box.position.z, box.end.z))
		_leg(legs[4 + i], corner, anchor)

static func _leg(leg: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var d := b - a
	var length := maxf(0.01, d.length())
	var up := d / length
	var side := up.cross(Vector3.FORWARD)
	if side.length_squared() < 1e-6:
		side = Vector3.RIGHT
	side = side.normalized()
	leg.transform = Transform3D(Basis(side, up * length, side.cross(up).normalized()), (a + b) * 0.5)
