class_name CraneShuttle
extends RefCounted

## Bridge cranes 0 and 2 shuttle cargo between the two repair pads facing each other across the hangar.
## Three items (the crane's turbine engine and two steel freight boxes) share four deck slots, two per pad.
## The crane picks the item waiting on its pad (never the one it just set down), carries it across, sets it
## in the free slot, then picks the other item waiting there and carries it back, forever. A period of legs
## returns every item to its slot, so the whole cycle is a pure function of the station clock.

const CRUISE_Y := 12.0         # station-space hook height while crossing: loads clear traffic and pad fittings
const BOX_LUG := Vector3(1.15, 2.42, 1.5)       # freight-box lifting eyes (tools/fleet/build_v1029_freecad_assets.py)
const BOX_BOUNDS := AABB(Vector3(-1.6, 0.0, -2.2), Vector3(3.2, 2.46, 4.4))
const BOX_SLING := 3.16        # hook -> box top: lugs ride 1.0m under the reels
const TURBINE_BOUNDS := AABB(Vector3(-1.9, -2.222, -2.38), Vector3(3.8, 2.9, 4.76))
const SLOT_LOCAL := [Vector3(4.5, 0.0, -12.5), Vector3(10.5, 0.0, -12.5)]  # inboard deck slots (port pad, +x inboard)

var station: StationHangar
var crane: Dictionary
var rig := CraneRig.new()
var items: Array[Dictionary] = []    # {"name", "node", "box", "sling", "rig", "kind"}
var slots: Array[Vector3] = []       # station-space deck points: [pad A slot 0, slot 1, pad B slot 0, slot 1]
var pads: Array[Node3D] = []
var legs: Array[Dictionary] = []     # CraneRig loads: {"item", "pick", "drop", "box", "sling", "t_attach", "t_release", "rot"}
var keys: Array[Dictionary] = []
var segments: Array[Dictionary] = []
var period := 0.0
var phase := 0.0
var zone := Vector2.ZERO

func setup(p_station: StationHangar, crane_index: int, pad_a: Node3D, pad_b: Node3D, box_ids: Array[String], p_phase: float) -> void:
	station = p_station
	crane = station.bridge_cranes[crane_index]
	crane["shuttled"] = true
	crane["payload_drop"] = CraneRig.TURBINE_HANG
	phase = p_phase
	pads = [pad_a, pad_b]
	for pad in pads:
		var inboard := -signf(pad.position.x)
		for s: Vector3 in SLOT_LOCAL:
			slots.append(pad.position + Vector3(s.x * inboard, s.y, s.z))
	var hook: Node3D = crane["hook"]
	rig.build(hook)
	items.append({"name": "turbine", "node": hook.get_node("CranePayload"), "box": TURBINE_BOUNDS,
		"sling": CraneRig.TURBINE_HANG - TURBINE_BOUNDS.end.y, "kind": "turbine",
		"rig": Vector2(CraneRig.HX_MIN, CraneRig.HZ_MIN)})
	for id in box_ids:
		var box := FleetArt.model(id, "ground")
		box.name = "%s_%d" % [id, crane_index]
		station.add_child(box)
		items.append({"name": box.name, "node": box, "box": BOX_BOUNDS, "sling": BOX_SLING, "kind": "box",
			"rig": CraneRig.clamp_spread(Vector2(BOX_LUG.x, BOX_LUG.z))})
	var z := slots[0].z
	zone = Vector2(z, z)
	_plan()

## Item frame resting on deck point `p` (yaw 0, its bounds centred over the point).
func _rest_frame(item: Dictionary, p: Vector3) -> Transform3D:
	var box: AABB = item["box"]
	var c := box.get_center()
	return Transform3D(Basis.IDENTITY, p - Vector3(c.x, box.position.y, c.z))

func _lift_local(item: Dictionary, idx: int) -> Vector3:
	if item["kind"] == "turbine":
		return CraneRig.turbine_lug(idx)
	var cs: Vector2 = CraneRig.CORNERS[idx]
	return Vector3(cs.x * BOX_LUG.x, BOX_LUG.y, cs.y * BOX_LUG.z)

func _yaw_off(item: Dictionary) -> float:
	return PI * 0.5 if item["kind"] == "turbine" else 0.0

func _plan() -> void:
	# Slot occupancy: turbine and box A on pad A, box B on pad B; the crane starts over pad A.
	var start_occ := [0, 1, 2, -1]
	var occ := start_occ.duplicate()
	var pad := 0
	var just := 1
	var seq: Array = []
	for _n in 48:
		var from := -1
		for s in [pad * 2, pad * 2 + 1]:
			if occ[s] >= 0 and occ[s] != just:
				from = s
		var to := (1 - pad) * 2 if occ[(1 - pad) * 2] < 0 else (1 - pad) * 2 + 1
		var it: int = occ[from]
		occ[to] = it
		occ[from] = -1
		seq.append([it, from, to])
		just = it
		pad = 1 - pad
		if pad == 0 and occ == start_occ and just == 1:
			break
	keys.clear()
	legs.clear()
	var first: Dictionary = items[seq[0][0]]
	var start := CraneRig.hook_for({"box": first["box"], "sling": first["sling"]}, _rest_frame(first, slots[seq[0][1]]))
	keys.append({"t": 0.0, "p": Vector3(start.x, CRUISE_Y, start.z)})
	var t := 0.0
	for step: Array in seq:
		var item: Dictionary = items[step[0]]
		var L := {"item": item, "box": item["box"], "sling": item["sling"],
			"pick": _rest_frame(item, slots[step[1]]), "drop": _rest_frame(item, slots[step[2]])}
		var pick_hook := CraneRig.hook_for(L, L["pick"])
		var drop_hook := CraneRig.hook_for(L, L["drop"])
		t = _travel(t, pick_hook, CRUISE_Y)
		t = _hoist(t, pick_hook.y)
		t = _hold(t, CraneRig.PAYOUT)
		L["t_attach"] = t
		t = _hold(t, CraneRig.DWELL)
		t = _hoist(t, CRUISE_Y)
		var t0 := t
		t = _travel(t, drop_hook, CRUISE_Y)
		L["rot"] = Vector2(t0, t)
		t = _hoist(t, drop_hook.y)
		L["t_release"] = t
		t = _hold(t, CraneRig.UNHOOK)
		t = _hoist(t, CRUISE_Y)
		legs.append(L)
		zone = Vector2(minf(zone.x, minf(pick_hook.z, drop_hook.z)), maxf(zone.y, maxf(pick_hook.z, drop_hook.z)))
	t = _travel(t, start, CRUISE_Y)
	period = t
	_build_segments()

func _build_segments() -> void:
	segments.clear()
	var n := legs.size()
	for k in range(-1, n + 1):
		var L: Dictionary = legs[posmod(k, n)]
		var shift := period * float(floori(float(k) / float(n)))  # -period, 0 or +period
		var item: Dictionary = L["item"]
		var off := _yaw_off(item)
		segments.append({"a": float(L["t_attach"]) + shift, "r": float(L["t_release"]) + shift, "rig": item["rig"], "off": 0.0,
			"yaw": func(c: float, h: Vector3) -> float: return CraneRig.load_frame(L, c - shift, h).basis.get_euler().y + off,
			"lift": func(idx: int, c: float, h: Vector3) -> Vector3: return CraneRig.load_frame(L, c - shift, h) * _lift_local(item, idx)})
	CraneRig.chain_offsets(segments, hook_at)

func _last() -> Vector3:
	return keys[keys.size() - 1]["p"]

func _travel(t: float, to: Vector3, y: float) -> float:
	var a := _last()
	var x := clampf(to.x, -CraneResupply.REACH_X, CraneResupply.REACH_X)
	var dur := maxf(3.0, maxf(absf(x - a.x) / CraneResupply.TRAVEL_X_SPEED, absf(to.z - a.z) / CraneResupply.TRAVEL_Z_SPEED))
	dur = maxf(dur, absf(y - a.y) / CraneResupply.HOIST_SPEED)
	keys.append({"t": t + dur, "p": Vector3(x, y, to.z)})
	return t + dur

func _hoist(t: float, y: float) -> float:
	var a := _last()
	var dur := maxf(2.0, absf(y - a.y) / CraneResupply.HOIST_SPEED)
	keys.append({"t": t + dur, "p": Vector3(a.x, y, a.z)})
	return t + dur

func _hold(t: float, span: float) -> float:
	keys.append({"t": t + span, "p": _last()})
	return t + span

## Station-space hook position at cycle clock `c` (any value; the cycle repeats every `period`).
func hook_at(c: float) -> Vector3:
	var cc := fposmod(c, period)
	for i in range(1, keys.size()):
		var k1: Dictionary = keys[i]
		if cc <= float(k1["t"]):
			var k0: Dictionary = keys[i - 1]
			var span := maxf(0.0001, float(k1["t"]) - float(k0["t"]))
			return (k0["p"] as Vector3).lerp(k1["p"] as Vector3, smoothstep(0.0, 1.0, (cc - float(k0["t"])) / span))
	return keys[keys.size() - 1]["p"]

func clock(age: float) -> float:
	return fposmod(age + phase, period)

## Station-space frame of item `item` at cycle clock `c` in [0, period).
func item_frame(item: Dictionary, c: float) -> Transform3D:
	var current: Dictionary = {}
	var last: Dictionary = {}
	for L in legs:
		if L["item"] != item:
			continue
		last = L
		if float(L["t_attach"]) <= c:
			current = L
	if current.is_empty():
		return last["drop"]
	if c < float(current["t_release"]):
		return CraneRig.load_frame(current, c, hook_at(c))
	return current["drop"]

func carried_leg(c: float) -> Dictionary:
	for L in legs:
		if c >= float(L["t_attach"]) and c < float(L["t_release"]):
			return L
	return {}

func rig_state(c: float) -> Dictionary:
	return CraneRig.state(segments, c, hook_at(c), hook_at)

func apply(age: float) -> void:
	var c := clock(age)
	var hook_p := hook_at(c)
	var hook: Node3D = crane["hook"]
	(crane["bridge"] as Node3D).position.z = hook_p.z
	(crane["trolley"] as Node3D).position.x = hook_p.x
	hook.position.y = hook_p.y - CraneResupply.HOOK_BASE_Y
	var cables: MeshInstance3D = crane["cables"]
	cables.position.y = hook.position.y + StationHangar.HOIST_PICKUP
	cables.scale.y = -cables.position.y
	for item in items:
		var frame := item_frame(item, c)
		var node: Node3D = item["node"]
		node.transform = Transform3D(Basis.IDENTITY, -hook_p) * frame if item["kind"] == "turbine" else frame
	var st := rig_state(c)
	rig.pose(hook_p, st["yaw"], st["dims"], st["bowls"])

## Collision & motion study over one full period (station-space oriented boxes).
func evaluate() -> Dictionary:
	var res := {"legs": legs.size(), "period": period, "reach_violations": 0, "rig_hits": 0, "load_hits": 0, "first_hit": "",
		"max_hook_speed": 0.0, "max_sling_speed": 0.0, "max_telescope_speed": 0.0, "wrap_error": 0.0, "rig_hidden": 0,
		"slots_used": 0, "items_moved": 0, "min_traffic_gap": INF}
	var fixtures := _pad_fixtures()
	const DT := 0.1
	var prev_hook := Vector3.INF
	var prev_bowls: Array = []
	var prev_spread := Vector2(-1.0, -1.0)
	var c := 0.0
	while c < period:
		var hook := hook_at(c)
		if absf(hook.x) > CraneResupply.REACH_X + 0.01:
			res["reach_violations"] = int(res["reach_violations"]) + 1
		if prev_hook.is_finite():
			res["max_hook_speed"] = maxf(float(res["max_hook_speed"]), hook.distance_to(prev_hook) / DT)
		prev_hook = hook
		var st := rig_state(c)
		var spread := CraneRig.clamp_spread(st["dims"])
		var carried := carried_leg(c)
		var obstacles: Array[Dictionary] = []
		obstacles.append_array(fixtures)
		for item in items:
			if carried.is_empty() or carried["item"] != item:
				obstacles.append({"name": String(item["name"]), "xf": item_frame(item, c), "box": _shrink(item["box"], 0.05)})
		var hits: Array[String] = []
		var blk := CraneRig.block_obb(hook)
		var spr := CraneRig.spreader_obb(hook, st["yaw"], spread)
		for ob in obstacles:
			if HumanoidCrew.obb_overlap(blk[0], blk[1], ob["xf"], ob["box"]) or HumanoidCrew.obb_overlap(spr[0], spr[1], ob["xf"], ob["box"]):
				hits.append("rig/" + String(ob["name"]))
		if not carried.is_empty():
			var frame := CraneRig.load_frame(carried, c, hook)
			var lbox := _shrink(carried["box"], 0.05)
			res["min_traffic_gap"] = minf(float(res["min_traffic_gap"]), station.traffic_gap(frame, carried["box"]))
			if HumanoidCrew.obb_overlap(spr[0], spr[1], frame, lbox):
				hits.append("rig/carried")
			for ob in obstacles:
				if HumanoidCrew.obb_overlap(frame, lbox, ob["xf"], ob["box"]):
					res["load_hits"] = int(res["load_hits"]) + 1
					hits.append("load/" + String(ob["name"]))
					break
		if not hits.is_empty():
			res["rig_hits"] = int(res["rig_hits"]) + 1
			if String(res["first_hit"]).is_empty():
				res["first_hit"] = "c=%.1f %s" % [c, ", ".join(hits)]
		var bowls: Array = []
		for b in st["bowls"]:
			bowls.append((b as Vector3) - hook)
		if not prev_bowls.is_empty():
			for i in bowls.size():
				res["max_sling_speed"] = maxf(float(res["max_sling_speed"]), (bowls[i] as Vector3).distance_to(prev_bowls[i]) / DT)
		prev_bowls = bowls
		if prev_spread.x >= 0.0:
			res["max_telescope_speed"] = maxf(float(res["max_telescope_speed"]), maxf(absf(spread.x - prev_spread.x), absf(spread.y - prev_spread.y)) / DT)
		prev_spread = spread
		c += DT
	# The loop closes seamlessly: hook, rig and every item match across the period boundary.
	var err := hook_at(period - 0.001).distance_to(hook_at(0.0))
	for item in items:
		err = maxf(err, item_frame(item, period - 0.001).origin.distance_to(item_frame(item, 0.0).origin))
	var s_end := rig_state(period - 0.001)
	var s_start := rig_state(0.0)
	for i in CraneRig.CORNERS.size():
		err = maxf(err, ((s_end["bowls"] as Array)[i] as Vector3).distance_to((s_start["bowls"] as Array)[i]))
	res["wrap_error"] = err
	var used := {}
	var moved := {}
	for L in legs:
		var pick_hook := CraneRig.hook_for(L, L["pick"])
		used[Vector2(pick_hook.x, pick_hook.z).snapped(Vector2.ONE * 0.1)] = true
		moved[L["item"]["name"]] = true
	res["slots_used"] = used.size()
	res["items_moved"] = moved.size()
	apply(0.0)
	for part in rig.parts:
		if not part.is_visible_in_tree():
			res["rig_hidden"] = int(res["rig_hidden"]) + 1
	return res

static func _shrink(b: AABB, m: float) -> AABB:
	return AABB(b.position + Vector3.ONE * m, (b.size - Vector3.ONE * 2.0 * m).max(Vector3.ONE * 0.01))

## Break the closure cycles (segments capture this plan) so the shuttle is freed with the hangar.
func dispose() -> void:
	segments.clear()
	legs.clear()
	items.clear()
	keys.clear()

# Every solid fitting on both pads (flat decals skipped; the drone's whole patrol envelope included).
func _pad_fixtures() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for pad in pads:
		for ch in pad.get_children():
			if not ch is Node3D or ch is MultiMeshInstance3D:
				continue
			var b := _tree_bounds(ch as Node3D)
			if b.size.y < 0.05:
				continue
			if String(ch.name).begins_with("Inspector"):
				b = b.grow(3.6)
			out.append({"name": "%s/%s" % [pad.name, ch.name], "xf": pad.transform, "box": b})
	return out

static func _tree_bounds(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	var stack: Array = [[n, n.transform]]
	while not stack.is_empty():
		var it: Array = stack.pop_back()
		var node: Node3D = it[0]
		var x: Transform3D = it[1]
		if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
			var b: AABB = x * (node as MeshInstance3D).mesh.get_aabb()
			out = b if first else out.merge(b)
			first = false
		for ch in node.get_children():
			if ch is Node3D:
				stack.append([ch, x * (ch as Node3D).transform])
	return out
