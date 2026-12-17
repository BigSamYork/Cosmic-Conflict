class_name CraneRig
extends RefCounted

## Bridge-crane rigging shared by every hangar crane: the four hoist falls reeve two sheaves in a
## bottom-block box girder; a swivel hook carries a telescoping spreader gantry whose main beam and
## headers extend to suit each load, and four hydraulic reels pay slings out onto the load's lift points
## and reel them back in. Nothing is ever hidden. Mating faces in tools/fleet/build_v1028_freecad_assets.py.

const DWELL := 2.6
const PAYOUT := 2.2            # hook held still while the reels pay the slings out onto the lift points
const REEL := 2.2              # hook held still while the reels take the slings back in
const UNHOOK := DWELL + REEL   # set-down -> slings stowed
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
const ROPE_PICKUP := 0.63      # hoist falls leave the block sheaves tangentially at this height
const TURBINE_LUG := Vector3(1.15, 0.678, 0.45)  # turbine payload sheave tops, used as lifting lugs
const TURBINE_HANG := 3.82     # turbine payload origin below the hook (lugs 0.95m under the reels)
# Rig-space reel corners (x sign, z sign); index 3 - i is the corner diagonally opposite i.
const CORNERS := [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]

var block: Node3D
var swivel: Node3D
var main_stages: Array[Dictionary] = []
var headers: Array[Node3D] = []
var header_stages: Array[Dictionary] = []
var reels: Array[Node3D] = []
var slings: Array[MeshInstance3D] = []
var sling_hooks: Array[Node3D] = []
var parts: Array[Node3D] = []

func build(hook: Node3D) -> void:
	block = FleetArt.model("hangar_crane_block", "ground")
	block.name = "CraneBottomBlock"
	hook.add_child(block)
	parts.append(block)
	swivel = Node3D.new()
	swivel.name = "SpreaderSwivel"
	hook.add_child(swivel)
	for id: String in ["hangar_crane_hook", "hangar_spreader_core"]:
		var part := FleetArt.model(id, "ground")
		swivel.add_child(part)
		parts.append(part)
	for sz: float in [1.0, -1.0]:
		var side := Node3D.new()
		side.basis = Basis(Vector3.UP, 0.0 if sz > 0.0 else PI)
		swivel.add_child(side)
		for k in MAIN_STAGES:
			var st := FleetArt.model("hangar_spreader_stage_%d" % (k + 1), "ground")
			side.add_child(st)
			main_stages.append({"node": st, "k": k})
			parts.append(st)
		var header := FleetArt.model("hangar_spreader_header", "ground")
		side.add_child(header)
		headers.append(header)
		parts.append(header)
		for sx: float in [1.0, -1.0]:
			var tip := Node3D.new()
			tip.basis = Basis(Vector3.UP, 0.0 if sx > 0.0 else PI)
			header.add_child(tip)
			for j in HEADER_STAGES:
				var hs := FleetArt.model("hangar_spreader_hstage_%d" % (j + 1), "ground")
				tip.add_child(hs)
				header_stages.append({"node": hs, "j": j})
				parts.append(hs)
			var reel := FleetArt.model("hangar_sling_reel", "ground")
			tip.add_child(reel)
			reels.append(reel)
			parts.append(reel)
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
		parts.append(sling)
		var end := FleetArt.model("hangar_sling_hook", "ground")
		hook.add_child(end)
		sling_hooks.append(end)
		parts.append(end)

## Station-space reel sling exit of corner `i` for a rig yaw and (hx, hz) spread.
static func sling_exit(i: int, hook: Vector3, yaw: float, dims: Vector2) -> Vector3:
	var cs: Vector2 = CORNERS[i]
	return hook + Basis(Vector3.UP, yaw) * Vector3(cs.x * dims.x, SLING_Y, cs.y * dims.y)

static func clamp_spread(dims: Vector2) -> Vector2:
	return Vector2(clampf(dims.x, HX_MIN, HX_MAX), clampf(dims.y, HZ_MIN, HZ_MAX))

## Turbine payload lug slung to rig corner `idx` when the rig is turned a quarter turn from the turbine.
static func turbine_lug(idx: int) -> Vector3:
	var cs: Vector2 = CORNERS[idx]
	return Vector3(cs.y * TURBINE_LUG.x, TURBINE_LUG.y, -cs.x * TURBINE_LUG.z)

## Group frame of slung load `L` ({"pick", "drop", "box", "sling", "rot", "t_attach", "t_release"}) at clock `c`.
static func load_frame(L: Dictionary, c: float, hook: Vector3) -> Transform3D:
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

## The hook hangs plumb above the load's centre of mass (bounds centre), `sling` above its top.
static func hook_for(L: Dictionary, frame: Transform3D) -> Vector3:
	var box: AABB = L["box"]
	return frame * box.get_center() + Vector3.UP * (box.size.y * 0.5 + float(L["sling"]))

# Segments are sling attachments in time order: {"a", "r", "rig": Vector2, "off": float,
# "yaw": Callable(c, hook) -> float, "lift": Callable(corner_idx, c, hook) -> Vector3 (station space)}.
static func seg_yaw(seg: Dictionary, c: float, hook: Vector3) -> float:
	return float((seg["yaw"] as Callable).call(c, hook)) + float(seg["off"])

static func seg_lift(seg: Dictionary, i: int, c: float, hook: Vector3) -> Vector3:
	var idx := i if int(roundf(float(seg["off"]) / PI)) % 2 == 0 else CORNERS.size() - 1 - i
	return (seg["lift"] as Callable).call(idx, c, hook)

## The spreader is symmetric under a half turn: give each segment the heading nearest the previous one.
static func chain_offsets(segments: Array[Dictionary], hook_fn: Callable) -> void:
	for i in range(1, segments.size()):
		var prev: Dictionary = segments[i - 1]
		var seg: Dictionary = segments[i]
		seg["off"] = 0.0
		var y_end := seg_yaw(prev, float(prev["r"]), hook_fn.call(float(prev["r"])))
		var y_raw := seg_yaw(seg, float(seg["a"]), hook_fn.call(float(seg["a"])))
		seg["off"] = PI * roundf((y_end - y_raw) / PI)

## Spreader heading, spread and the four sling-hook bowl points at clock `c` (hook position `hook`).
static func state(segments: Array[Dictionary], c: float, hook: Vector3, hook_fn: Callable) -> Dictionary:
	var bowls: Array[Vector3] = []
	for seg in segments:
		if c >= float(seg["a"]) and c <= float(seg["r"]):
			for i in CORNERS.size():
				bowls.append(seg_lift(seg, i, c, hook))
			return {"yaw": seg_yaw(seg, c, hook), "dims": seg["rig"], "bowls": bowls, "attached": true}
	var nxt := 1
	while nxt < segments.size() - 1 and float(segments[nxt]["a"]) < c:
		nxt += 1
	var prev: Dictionary = segments[nxt - 1]
	var next: Dictionary = segments[nxt]
	var r := float(prev["r"])
	var a := float(next["a"])
	var hook_r: Vector3 = hook_fn.call(r)
	var hook_a: Vector3 = hook_fn.call(a)
	var w0 := r + UNHOOK
	var w1 := a - PAYOUT
	# Telescope and slew while the slings are stowed (hoist, traverse, lower), done before the pay-out.
	var u := smoothstep(w0, lerpf(w0, w1, 0.85), c) if w1 > w0 else (0.0 if c < w0 else 1.0)
	var yaw := lerpf(seg_yaw(prev, r, hook_r), seg_yaw(next, a, hook_a), u)
	var dims := (prev["rig"] as Vector2).lerp(next["rig"] as Vector2, u)
	var p_prev := 1.0 - smoothstep(r + DWELL, w0, c)
	var p_next := smoothstep(w1, a, c)
	for i in CORNERS.size():
		var stub := sling_exit(i, hook, yaw, dims) + Vector3.DOWN * (SLING_STUB + SLING_HOOK)
		if p_prev > 0.0:
			bowls.append(stub.lerp(seg_lift(prev, i, r, hook_r), p_prev))
		else:
			bowls.append(stub.lerp(seg_lift(next, i, a, hook_a), p_next))
	return {"yaw": yaw, "dims": dims, "bowls": bowls, "attached": false}

func pose(hook_p: Vector3, yaw: float, dims: Vector2, bowls: Array) -> void:
	var spread := clamp_spread(dims)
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

## Oriented boxes for clearance studies: the bottom block (hook frame) and the spreader (rig frame).
static func block_obb(hook: Vector3) -> Array:
	return [Transform3D(Basis.IDENTITY, hook), AABB(Vector3(-1.5, -0.5, -0.62), Vector3(3.0, 1.75, 1.24))]

static func spreader_obb(hook: Vector3, yaw: float, dims: Vector2) -> Array:
	var s := clamp_spread(dims)
	return [Transform3D(Basis(Vector3.UP, yaw), hook),
		AABB(Vector3(-s.x - 0.30, SLING_Y - 0.08, -s.y - 0.25), Vector3(2.0 * s.x + 0.60, -1.0 - SLING_Y + 0.08, 2.0 * s.y + 0.50))]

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
