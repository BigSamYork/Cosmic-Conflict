class_name CraneResupply
extends RefCounted

## Stateless crane-1 resupply choreography for the Astra Hangar humanoid repair pad (Port bay 3).
## Crane 1 parks its turbine beside the supply crate on Stbd bay 3, rolls the crate cover open and carries
## the severed hull section, the main hull half and three part bundles across the hangar, then closes the
## crate and re-slings its turbine. Everything is a pure function of the window clock `c` (seconds).
## The rigging (bottom block, swivel hook, telescoping spreader, sling reels) is a shared CraneRig.

const CRUISE_Y := 22.0         # station-space hook height while traversing: loads clear the launch lane traffic (block 1m under the trolley)
const HOOK_BASE_Y := 25.01     # bridge (23.4) + trolley (1.61): hook.position.y = world_y - HOOK_BASE_Y
const REACH_X := 36.8          # trolley centre limit inside the end trucks (39.4m truck face - 2.54m half width)
const ZONE_Z := Vector2(-19.0, 39.5)  # bridge-centre z range between the runway end and the z=44/52 gantries
const TRAVEL_X_SPEED := 3.0
const TRAVEL_Z_SPEED := 2.6
const HOIST_SPEED := 2.4
const RETURN_BLEND := 18.0
const HOOK_RAISE := 1.8        # patrol higher to make up for the slung turbine
const DWELL := CraneRig.DWELL
const PAYOUT := CraneRig.PAYOUT
const REEL := CraneRig.REEL
const UNHOOK := CraneRig.UNHOOK
const SLING_Y := CraneRig.SLING_Y
const HZ_MIN := CraneRig.HZ_MIN
const HZ_MAX := CraneRig.HZ_MAX
const HX_MIN := CraneRig.HX_MIN
const HX_MAX := CraneRig.HX_MAX
const TURBINE_HANG := CraneRig.TURBINE_HANG
const ROPE_PICKUP := CraneRig.ROPE_PICKUP
const CORNERS := CraneRig.CORNERS

var station: StationHangar
var crew: HumanoidCrew
var crane: Dictionary
var crate: SupplyCrate
var turbine: Node3D
var turbine_rest := Transform3D.IDENTITY
var keys: Array[Dictionary] = []     # {"t", "p": Vector3 (x, hook_y, z) station space}
var loads: Array[Dictionary] = []
var segments: Array[Dictionary] = [] # CraneRig sling attachments in time order
var duration := 0.0
var lid_open := Vector2.ZERO         # open window [t0, t1]
var lid_close := Vector2.ZERO
var turbine_off := 0.0               # turbine set down on the deck
var turbine_on := 0.0                # slings back on the turbine's lugs
var turbine_lifted := 0.0            # re-slung turbine hoisted clear of the crate
var turbine_yaw_window := Vector2.ZERO
var window_age0 := 0.0
var rig := CraneRig.new()
var rig_parts: Array[Node3D] = []

func setup(p_station: StationHangar, p_crew: HumanoidCrew, p_crate: SupplyCrate) -> void:
	station = p_station
	crew = p_crew
	crate = p_crate
	crane = station.bridge_cranes[1]
	crane["payload_drop"] = TURBINE_HANG
	crane["hook_raise"] = HOOK_RAISE
	turbine = (crane["hook"] as Node3D).get_node("CranePayload")
	rig.build(crane["hook"])
	rig_parts = rig.parts

## Loads are dictionaries: {"name", "members": [{"node", "rel": Transform3D}], "space": Node3D (members' parent),
## "pick": Transform3D, "drop": Transform3D (station space group frames), "box": AABB (group-local bounds),
## "sling": float (hook -> box top), "surfaces": [{"tri": TriangleMesh, "xf": Transform3D (group-local)}]}.
## Order of the array is the delivery order.
func plan(p_loads: Array[Dictionary], p_turbine_rest: Transform3D) -> void:
	loads = p_loads
	turbine_rest = p_turbine_rest
	keys.clear()
	var cur := Vector3(0.0, CRUISE_Y, crate.position.z)  # placeholder start, replaced by the live sine pose
	keys.append({"t": 0.0, "p": cur, "dynamic": true})
	var t := 0.0
	# 1. Park the turbine on the deck beside the crate (rotating it a quarter turn on the swivel).
	var rest_hook := turbine_rest.origin + Vector3.UP * TURBINE_HANG
	t = _travel(t, rest_hook.x, rest_hook.z, CRUISE_Y, 16.0)
	turbine_yaw_window = Vector2(0.0, t)
	t = _hoist(t, rest_hook.y)
	turbine_off = t
	t = _hold(t, UNHOOK)
	t = _hoist(t, CRUISE_Y)
	lid_open = Vector2(turbine_off + 0.6, turbine_off + 8.0)
	t = maxf(t, lid_open.y - 2.0)
	# 2. Each load: lower the spreader, pay the slings out, lift; carry across; set down, reel in.
	for L in loads:
		_fit_lifts(L)
		var pick_hook := CraneRig.hook_for(L, L["pick"])
		var drop_hook := CraneRig.hook_for(L, L["drop"])
		t = _travel(t, pick_hook.x, pick_hook.z, CRUISE_Y)
		t = _hoist(t, pick_hook.y)
		t = _hold(t, PAYOUT)
		L["t_attach"] = t
		t = _hold(t, DWELL)
		t = _hoist(t, CRUISE_Y)
		var t_travel0 := t
		t = _travel(t, drop_hook.x, drop_hook.z, CRUISE_Y)
		L["rot"] = Vector2(t_travel0, t)
		if L.has("wait_until"):
			t = _hold(maxf(t, float(L["wait_until"])), 0.0)
		t = _hoist(t, drop_hook.y)
		L["t_release"] = t
		if L.has("on_release"):
			(L["on_release"] as Callable).call(L, float(L["t_release"]))
		t = _hold(t, UNHOOK)
		t = _hoist(t, CRUISE_Y)
	# Close once the last load is halfway across the hangar, well clear of the cover's drum.
	var last_rot: Vector2 = loads[loads.size() - 1]["rot"]
	var close0 := (last_rot.x + last_rot.y) * 0.5
	lid_close = Vector2(close0, close0 + 8.0)
	# 3. Re-sling the turbine and return to the overhead patrol.
	t = maxf(t, lid_close.x)
	t = _travel(t, rest_hook.x, rest_hook.z, CRUISE_Y)
	t = _hoist(t, rest_hook.y)
	t = _hold(t, PAYOUT)
	turbine_on = t
	t = _hold(t, DWELL)
	t = _hoist(t, CRUISE_Y)
	turbine_lifted = t
	duration = t + RETURN_BLEND
	_build_segments()

func _build_segments() -> void:
	segments.clear()
	var rig_t := Vector2(HX_MIN, HZ_MIN)
	var t_yaw := func(c: float, _h: Vector3) -> float: return _turbine_yaw(c) + PI * 0.5
	var t_lift := func(idx: int, c: float, h: Vector3) -> Vector3: return turbine_xf(c, h) * CraneRig.turbine_lug(idx)
	segments.append({"a": -INF, "r": turbine_off, "rig": rig_t, "off": 0.0, "yaw": t_yaw, "lift": t_lift})
	for L in loads:
		segments.append({"a": float(L["t_attach"]), "r": float(L["t_release"]), "rig": L["rig"], "off": 0.0,
			"yaw": func(c: float, h: Vector3) -> float: return CraneRig.load_frame(L, c, h).basis.get_euler().y,
			"lift": func(idx: int, c: float, h: Vector3) -> Vector3: return CraneRig.load_frame(L, c, h) * ((L["lifts"] as Array)[idx] as Vector3)})
	segments.append({"a": turbine_on, "r": INF, "rig": rig_t, "off": 0.0, "yaw": t_yaw, "lift": t_lift})
	CraneRig.chain_offsets(segments, func(c: float) -> Vector3: return hook_at(c, 0.0))

# Lift points on the load's real top surface under the four reels (shrinking the pattern until all four land).
func _fit_lifts(L: Dictionary) -> void:
	var box: AABB = L["box"]
	var c := box.get_center()
	var hx := clampf(box.size.x * 0.36, 0.2, HX_MAX)
	var hz := clampf(box.size.z * 0.34, 0.2, HZ_MAX)
	for f: float in [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3]:
		var pts: Array[Vector3] = []
		for cs: Vector2 in CORNERS:
			var hit := _surface_top(L, Vector2(c.x + cs.x * hx * f, c.z + cs.y * hz * f))
			if not hit.is_finite():
				break
			pts.append(hit)
		if pts.size() == CORNERS.size():
			L["lifts"] = pts
			L["rig"] = CraneRig.clamp_spread(Vector2(hx * f, hz * f))
			return
	var top: Array[Vector3] = []
	for cs: Vector2 in CORNERS:
		top.append(Vector3(c.x + cs.x * 0.1, box.end.y, c.z + cs.y * 0.1))
	L["lifts"] = top
	L["rig"] = Vector2(HX_MIN, HZ_MIN)

func _surface_top(L: Dictionary, xz: Vector2) -> Vector3:
	var box: AABB = L["box"]
	var best := Vector3.INF
	for s: Dictionary in L.get("surfaces", []):
		var xf: Transform3D = s["xf"]
		var inv := xf.affine_inverse()
		var hit: Dictionary = (s["tri"] as TriangleMesh).intersect_ray(inv * Vector3(xz.x, box.end.y + 1.0, xz.y), inv.basis * Vector3.DOWN)
		if not hit.is_empty():
			var p: Vector3 = xf * (hit["position"] as Vector3)
			if not best.is_finite() or p.y > best.y:
				best = p
	return best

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

func _hold(t: float, span: float) -> float:
	keys.append({"t": t + span, "p": _last()})
	return t + span

## Live sine patrol pose of crane 1 at station age `a`: (trolley x, hook world y, bridge z).
func sine_pose(a: float) -> Vector3:
	var p: float = crane["phase"]
	var z := float(crane["base_z"]) + sin(a * 0.24 + p) * 21.0
	var x := sin(a * 0.38 + p * 1.3) * 26.0
	var hy := -5.87 + float(crane.get("hook_raise", 0.0)) + sin(a * 0.62 + p * 0.8) * 1.35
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
	return CraneRig.load_frame(L, c, hook)

func carried_load(c: float) -> Dictionary:
	for L in loads:
		if c >= float(L["t_attach"]) and c < float(L["t_release"]):
			return L
	return {}

func turbine_parked(c: float) -> bool:
	return c >= turbine_off and c < turbine_on

func _turbine_yaw(c: float) -> float:
	var rest_yaw := turbine_rest.basis.get_euler().y
	if c < turbine_off:
		return rest_yaw * smoothstep(turbine_yaw_window.x, turbine_yaw_window.y, c)
	# Swing back to the patrol heading only once the hoist has lifted it clear of the crate.
	return rest_yaw * (1.0 - smoothstep(turbine_lifted, turbine_lifted + 6.0, c))

## Station-space turbine pose: hanging on the slings, or parked on the deck.
func turbine_xf(c: float, hook: Vector3) -> Transform3D:
	if turbine_parked(c):
		return turbine_rest
	return Transform3D(Basis(Vector3.UP, _turbine_yaw(c)), hook + Vector3.DOWN * TURBINE_HANG)

## Spreader heading, spread and the four sling-hook bowl points at window clock `c`.
func rig_state(c: float, hook: Vector3, age0: float) -> Dictionary:
	return CraneRig.state(segments, c, hook, func(t: float) -> Vector3: return hook_at(t, age0))

## Apply the crane, crate cover, turbine and rigging for window clock `c`; returns the hook position.
func apply(c: float, age_at_window_start: float) -> Vector3:
	window_age0 = age_at_window_start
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
	turbine.transform = Transform3D(Basis.IDENTITY, -hook_p) * turbine_xf(c, hook_p)
	var st := rig_state(c, hook_p, age_at_window_start)
	rig.pose(hook_p, st["yaw"], st["dims"], st["bowls"])
	return hook_p

## Break the closure cycles (segments capture this plan) so the plan is freed with the hangar.
func dispose() -> void:
	segments.clear()
	loads.clear()
	keys.clear()

## Overhead patrol: spreader stowed across the turbine, slings on its lugs.
func rest() -> void:
	crate.set_lid_open(0.0)
	turbine.transform = Transform3D(Basis.IDENTITY, Vector3.DOWN * TURBINE_HANG)
	if segments.is_empty():
		return
	var st := CraneRig.state(segments, -1.0, Vector3.ZERO, func(_t: float) -> Vector3: return Vector3.ZERO)
	rig.pose(Vector3.ZERO, st["yaw"], st["dims"], st["bowls"])
