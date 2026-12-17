class_name CraneResupply
extends RefCounted

## Stateless crane-1 resupply choreography for the Astra Hangar humanoid repair pad (Port bay 3).
## Crane 1 parks its turbine beside the supply crate on Stbd bay 3, opens the crate and carries the
## severed hull section, the main hull half and three part bundles across the hangar, then re-lids the
## crate and re-hooks its turbine. Everything is a pure function of the window clock `c` (seconds).
##
## Rigging (always fitted, never hidden): the four hoist falls reeve two sheaves in a bottom-block box
## girder; a swivel hook carries a telescoping spreader gantry whose main beam and headers extend to
## suit each load, and four hydraulic reels pay the slings out onto the load's lift points and reel them
## back in. The turbine rides the same slings, its sheave banks serving as lifting lugs.

const CRUISE_Y := 9.0          # station-space hook height while traversing (loads clear every pad fitting)
const HOOK_BASE_Y := 25.01     # bridge (23.4) + trolley (1.61): hook.position.y = world_y - HOOK_BASE_Y
const REACH_X := 36.8          # trolley centre limit inside the end trucks (39.4m truck face - 2.54m half width)
const ZONE_Z := Vector2(-19.0, 39.5)  # bridge-centre z range between the runway end and the z=44/52 gantries
const TRAVEL_X_SPEED := 3.0
const TRAVEL_Z_SPEED := 2.6
const HOIST_SPEED := 2.4
const DWELL := 2.6
const PAYOUT := 2.2            # hook held still while the reels pay the slings out onto the lift points
const REEL := 2.2              # hook held still while the reels take the slings back in
const UNHOOK := DWELL + REEL   # set-down -> slings stowed
const RETURN_BLEND := 18.0

# Hook-space rigging dimensions; mating faces in tools/fleet/build_v1028_freecad_assets.py.
const SPREADER_YC := -1.77
const MAIN_HOUSING := 0.95
const MAIN_STAGE_LEN := 1.85
const MAIN_STAGES := 3
const MAIN_OVERLAP := 0.40
const HEADER_HALF := 0.55
const HEADER_STAGE_LEN := 0.90
const HEADER_STAGES := 2
const HEADER_OVERLAP := 0.30
const HEADER_OFFSET := 0.20    # header centre beyond the last main stage's end face
const SLING_EXIT := Vector3(0.12, -0.42, 0.0)
const SLING_Y := SPREADER_YC + SLING_EXIT.y
const HZ_MIN := MAIN_HOUSING + HEADER_OFFSET
const HZ_MAX := HZ_MIN + MAIN_STAGES * (MAIN_STAGE_LEN - MAIN_OVERLAP)
const HX_MIN := HEADER_HALF + SLING_EXIT.x
const HX_MAX := HX_MIN + HEADER_STAGES * (HEADER_STAGE_LEN - HEADER_OVERLAP)
const SLING_STUB := 0.28       # sling left hanging below a reel when stowed
const SLING_HOOK := 0.30       # sling-end hook: eye to bowl
const TURBINE_LUG := Vector3(1.15, 0.678, 0.45)  # payload sheave tops, used as lifting lugs
const TURBINE_HANG := 3.82     # payload origin below the hook (lugs 0.95m under the reels)
const HOOK_RAISE := 1.8
const ROPE_PICKUP := 0.63      # hoist falls leave the block sheaves tangentially at this height
# Rig-space reel corners (x sign, z sign); index 3 - i is the corner diagonally opposite i.
const CORNERS := [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]

var station: StationHangar
var crew: HumanoidCrew
var crane: Dictionary
var crate: SupplyCrate
var turbine: Node3D
var turbine_rest := Transform3D.IDENTITY
var keys: Array[Dictionary] = []     # {"t", "p": Vector3 (x, hook_y, z) station space}
var loads: Array[Dictionary] = []
var segments: Array[Dictionary] = [] # sling attachments in time order: {"a", "r", "rig": Vector2, "off", "load"?}
var duration := 0.0
var lid_open := Vector2.ZERO         # open window [t0, t1]
var lid_close := Vector2.ZERO
var turbine_off := 0.0               # turbine set down on the deck
var turbine_on := 0.0                # slings back on the turbine's lugs
var turbine_lifted := 0.0            # re-slung turbine hoisted clear of the crate
var turbine_yaw_window := Vector2.ZERO
var window_age0 := 0.0
var block: Node3D
var swivel: Node3D
var main_stages: Array[Dictionary] = []
var headers: Array[Node3D] = []
var header_stages: Array[Dictionary] = []
var reels: Array[Node3D] = []
var slings: Array[MeshInstance3D] = []
var sling_hooks: Array[Node3D] = []
var rig_parts: Array[Node3D] = []

func setup(p_station: StationHangar, p_crew: HumanoidCrew, p_crate: SupplyCrate) -> void:
	station = p_station
	crew = p_crew
	crate = p_crate
	crane = station.bridge_cranes[1]
	crane["payload_drop"] = TURBINE_HANG
	# Patrol higher to make up for the slung turbine (the block still clears the trolley by 0.75m).
	crane["hook_raise"] = HOOK_RAISE
	turbine = (crane["hook"] as Node3D).get_node("CranePayload")
	_build_rigging()

func _build_rigging() -> void:
	var hook: Node3D = crane["hook"]
	block = FleetArt.model("hangar_crane_block", "ground")
	block.name = "CraneBottomBlock"
	hook.add_child(block)
	rig_parts.append(block)
	swivel = Node3D.new()
	swivel.name = "SpreaderSwivel"
	hook.add_child(swivel)
	for id: String in ["hangar_crane_hook", "hangar_spreader_core"]:
		var part := FleetArt.model(id, "ground")
		swivel.add_child(part)
		rig_parts.append(part)
	for sz: float in [1.0, -1.0]:
		var side := Node3D.new()
		side.basis = Basis(Vector3.UP, 0.0 if sz > 0.0 else PI)
		swivel.add_child(side)
		for k in MAIN_STAGES:
			var st := FleetArt.model("hangar_spreader_stage_%d" % (k + 1), "ground")
			side.add_child(st)
			main_stages.append({"node": st, "k": k})
			rig_parts.append(st)
		var header := FleetArt.model("hangar_spreader_header", "ground")
		side.add_child(header)
		headers.append(header)
		rig_parts.append(header)
		for sx: float in [1.0, -1.0]:
			var tip := Node3D.new()
			tip.basis = Basis(Vector3.UP, 0.0 if sx > 0.0 else PI)
			header.add_child(tip)
			for j in HEADER_STAGES:
				var hs := FleetArt.model("hangar_spreader_hstage_%d" % (j + 1), "ground")
				tip.add_child(hs)
				header_stages.append({"node": hs, "j": j})
				rig_parts.append(hs)
			var reel := FleetArt.model("hangar_sling_reel", "ground")
			tip.add_child(reel)
			reels.append(reel)
			rig_parts.append(reel)
	var wire := StandardMaterial3D.new()
	wire.albedo_color = Color("#2b2f33")
	wire.roughness = 0.45
	wire.metallic = 0.7
	var rope := CylinderMesh.new()
	rope.top_radius = 0.022
	rope.bottom_radius = 0.022
	rope.height = 1.0
	rope.radial_segments = 6
	rope.rings = 1
	for i in CORNERS.size():
		var sling := MeshInstance3D.new()
		sling.name = "Sling_%d" % i
		sling.mesh = rope
		sling.material_override = wire
		sling.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		hook.add_child(sling)
		slings.append(sling)
		rig_parts.append(sling)
		var end := FleetArt.model("hangar_sling_hook", "ground")
		hook.add_child(end)
		sling_hooks.append(end)
		rig_parts.append(end)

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
	t = _travel(t, rest_hook.x, rest_hook.z, maxf(CRUISE_Y, 14.0), 16.0)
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
		var pick_hook := _hook_for(L, L["pick"])
		var drop_hook := _hook_for(L, L["drop"])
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
	# Close once the last load is halfway across the hangar, well clear of the lid's swing.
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
	t = _hoist(t, 14.0)
	turbine_lifted = t
	duration = t + RETURN_BLEND
	_build_segments()

func _build_segments() -> void:
	segments.clear()
	var rig_t := Vector2(HX_MIN, HZ_MIN)
	segments.append({"a": -INF, "r": turbine_off, "rig": rig_t, "off": 0.0})
	for L in loads:
		segments.append({"a": float(L["t_attach"]), "r": float(L["t_release"]), "rig": L["rig"], "off": 0.0, "load": L})
	segments.append({"a": turbine_on, "r": INF, "rig": rig_t, "off": 0.0})
	# The spreader is symmetric under a half turn: pick the equivalent heading nearest the previous one.
	for i in range(1, segments.size()):
		var prev: Dictionary = segments[i - 1]
		var seg: Dictionary = segments[i]
		var y_end := _seg_yaw(prev, float(prev["r"]), hook_at(float(prev["r"]), 0.0))
		var y_raw := _seg_yaw(seg, float(seg["a"]), hook_at(float(seg["a"]), 0.0))
		seg["off"] = PI * roundf((y_end - y_raw) / PI)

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
			L["rig"] = Vector2(clampf(hx * f, HX_MIN, HX_MAX), clampf(hz * f, HZ_MIN, HZ_MAX))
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

func _seg_yaw(seg: Dictionary, c: float, hook: Vector3) -> float:
	if seg.has("load"):
		return load_frame(seg["load"], c, hook).basis.get_euler().y + float(seg["off"])
	return _turbine_yaw(c) + PI * 0.5 + float(seg["off"])

# Station-space lift point that rig corner `i` is slung to while `seg` is attached.
func _seg_lift(seg: Dictionary, i: int, c: float, hook: Vector3) -> Vector3:
	var idx := i if int(roundf(float(seg["off"]) / PI)) % 2 == 0 else CORNERS.size() - 1 - i
	if seg.has("load"):
		var L: Dictionary = seg["load"]
		return load_frame(L, c, hook) * ((L["lifts"] as Array)[idx] as Vector3)
	var cs: Vector2 = CORNERS[idx]
	return turbine_xf(c, hook) * Vector3(cs.y * TURBINE_LUG.x, TURBINE_LUG.y, -cs.x * TURBINE_LUG.z)

## Station-space reel sling exit of corner `i` for a rig yaw and (hx, hz) spread.
static func sling_exit(i: int, hook: Vector3, yaw: float, dims: Vector2) -> Vector3:
	var cs: Vector2 = CORNERS[i]
	return hook + Basis(Vector3.UP, yaw) * Vector3(cs.x * dims.x, SLING_Y, cs.y * dims.y)

## Spreader heading, spread and the four sling-hook bowl points at window clock `c`.
func rig_state(c: float, hook: Vector3, age0: float) -> Dictionary:
	var bowls: Array[Vector3] = []
	var si := -1
	for i in segments.size():
		if c >= float(segments[i]["a"]) and c <= float(segments[i]["r"]):
			si = i
			break
	if si >= 0:
		var seg: Dictionary = segments[si]
		for i in CORNERS.size():
			bowls.append(_seg_lift(seg, i, c, hook))
		return {"yaw": _seg_yaw(seg, c, hook), "dims": seg["rig"], "bowls": bowls, "attached": true}
	var nxt := 1
	while nxt < segments.size() - 1 and float(segments[nxt]["a"]) < c:
		nxt += 1
	var prev: Dictionary = segments[nxt - 1]
	var next: Dictionary = segments[nxt]
	var r := float(prev["r"])
	var a := float(next["a"])
	var hook_r := hook_at(r, age0)
	var hook_a := hook_at(a, age0)
	var w0 := r + UNHOOK
	var w1 := a - PAYOUT
	# Telescope and slew while the slings are stowed (hoist, traverse, lower), done before the pay-out.
	var u := smoothstep(w0, lerpf(w0, w1, 0.85), c) if w1 > w0 else (0.0 if c < w0 else 1.0)
	var yaw := lerpf(_seg_yaw(prev, r, hook_r), _seg_yaw(next, a, hook_a), u)
	var dims := (prev["rig"] as Vector2).lerp(next["rig"] as Vector2, u)
	var p_prev := 1.0 - smoothstep(r + DWELL, w0, c)
	var p_next := smoothstep(w1, a, c)
	for i in CORNERS.size():
		var stub := sling_exit(i, hook, yaw, dims) + Vector3.DOWN * (SLING_STUB + SLING_HOOK)
		if p_prev > 0.0:
			bowls.append(stub.lerp(_seg_lift(prev, i, r, hook_r), p_prev))
		else:
			bowls.append(stub.lerp(_seg_lift(next, i, a, hook_a), p_next))
	return {"yaw": yaw, "dims": dims, "bowls": bowls, "attached": false}

## Apply the crane, crate lid, turbine and rigging for window clock `c`; returns the hook position.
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
	_pose_rig(hook_p, st["yaw"], st["dims"], st["bowls"])
	return hook_p

## Overhead patrol: spreader stowed across the turbine, slings on its lugs.
func rest() -> void:
	crate.set_lid_open(0.0)
	turbine.transform = Transform3D(Basis.IDENTITY, Vector3.DOWN * TURBINE_HANG)
	var st := rig_state(-1.0, Vector3.ZERO, 0.0) if not segments.is_empty() else {}
	if st.is_empty():
		return
	_pose_rig(Vector3.ZERO, st["yaw"], st["dims"], st["bowls"])

func _pose_rig(hook_p: Vector3, yaw: float, dims: Vector2, bowls: Array) -> void:
	var spread := Vector2(clampf(dims.x, HX_MIN, HX_MAX), clampf(dims.y, HZ_MIN, HZ_MAX))
	var dz := spread.y - HZ_MIN
	var dx := spread.x - HX_MIN
	swivel.basis = Basis(Vector3.UP, yaw)
	for s in main_stages:
		(s["node"] as Node3D).position = Vector3(0.0, SPREADER_YC, MAIN_HOUSING + dz * float(int(s["k"]) + 1) / MAIN_STAGES)
	for h in headers:
		h.position = Vector3(0.0, SPREADER_YC, HZ_MIN + dz)
	for s in header_stages:
		(s["node"] as Node3D).position = Vector3(HEADER_HALF + dx * float(int(s["j"]) + 1) / HEADER_STAGES, 0.0, 0.0)
	for r in reels:
		r.position = Vector3(HEADER_HALF + dx, 0.0, 0.0)
	for i in CORNERS.size():
		var a := sling_exit(i, Vector3.ZERO, yaw, spread)
		var bowl: Vector3 = (bowls[i] as Vector3) - hook_p
		var d := bowl - a
		var dir := d.normalized() if d.length_squared() > 1e-6 else Vector3.DOWN
		var eye := bowl - dir * SLING_HOOK
		_leg(slings[i], a, eye)
		sling_hooks[i].transform = Transform3D(_hang_basis(dir), eye)

# Basis whose -Y runs along `dir` (the sling-end hook hangs in line with its sling).
static func _hang_basis(dir: Vector3) -> Basis:
	var y := -dir.normalized()
	var x := Vector3.FORWARD.cross(y)
	if x.length_squared() < 1e-6:
		x = Vector3.RIGHT
	x = x.normalized()
	return Basis(x, y, x.cross(y).normalized())

static func _leg(leg: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var d := b - a
	var length := maxf(0.01, d.length())
	var up := d / length
	var side := up.cross(Vector3.FORWARD)
	if side.length_squared() < 1e-6:
		side = Vector3.RIGHT
	side = side.normalized()
	leg.transform = Transform3D(Basis(side, up * length, side.cross(up).normalized()), (a + b) * 0.5)
