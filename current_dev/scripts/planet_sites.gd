extends RefCounted
## Save and contract data has no dependency on a loaded planet or a renderer.
## Coordinates are metres in the local survey basin. A waypoint index always
## names the same pad for the same planet, on every pilot's chart.

const BIOMES := ["basalt", "ice", "mesa", "lagoon", "steppe", "dusk"]
const DISTRICTS := ["Volcanic shelf", "Glacier valley", "Sandstone basin",
	"Tidal islands", "High grasslands", "Twilight plain"]
const CATALOGUE := [
	"Alhena", "Lacerta", "Indus", "Norma", "Crux", "Atlas", "Argo", "Atria",
	"Aquila", "Elara", "Hamal", "Mira", "Vela", "Pavo", "Ariel", "Cygnus",
	"Capella", "Rigel", "Albireo", "Kochab", "Despina", "Mizar", "Orion", "Pallas",
	"Rhea", "Vesta", "Hadar", "Carina", "Enceladus", "Altair", "Puck", "Hyperion",
]
const SITES := ["Archive", "Relay", "Vents"]
const PREPARATIONS := ["Restore breaker power", "Pick up the spare fuse", "Collect the assay kit"]
const TASKS := ["Recover the archive", "Repair the relay", "Take a sample"]
const MAX_SPEED := 84.0
const MIN_ALTITUDE := 34.0
const MAX_ALTITUDE := 200.0
const MAX_LOOK := 1.1
const LIMIT := 960.0
const WALK_LIMIT := 40.0
const GUARDS := [8, 9, 5, 5] # laser, launcher, two interceptors

static func biome(planet: Dictionary) -> int:
	var id := BIOMES.find(planet.get("biome", ""))
	return id if id >= 0 else posmod(int(planet.seed), BIOMES.size())

static func site_name(planet: Dictionary, index: int) -> String:
	var id := posmod(int(planet.seed) ^ (int(planet.seed) >> 11), CATALOGUE.size())
	return "%s %s" % [CATALOGUE[(id + index * 11) % CATALOGUE.size()], SITES[index]]

static func task_name(index: int) -> String:
	return TASKS[index]

static func waypoints(planet: Dictionary) -> PackedVector2Array:
	# Divide the basin into three non-overlapping wedges, then vary bearing
	# and range. Keep layout generation independent of cosmetic randomness.
	var rng := RandomNumberGenerator.new()
	rng.seed = int(planet.seed) ^ 0x53358
	var angle := rng.randf_range(-0.39, 0.39)
	var pads := PackedVector2Array()
	for i in SITES.size():
		var bearing := angle + i * TAU / 3.0 + rng.randf_range(-0.22, 0.22)
		pads.append(Vector2.UP.rotated(bearing) * rng.randf_range(365.0, 660.0))
	return pads

# JSON numbers may arrive as floats. Restrict positions, bit masks and poses
# before they reach transforms, array indices or a contract payout.
static func valid_state(data: Dictionary) -> bool:
	if data.is_empty():
		return true # Newly dispatched, before the first flight checkpoint.
	if data.get("mode") not in ["flight", "landed", "walk"] or typeof(data.get("auto")) != TYPE_BOOL:
		return false
	var bounds := {
		"x": LIMIT + 0.1, "z": LIMIT + 0.1, "yaw": PI + 0.001, "altitude": MAX_ALTITUDE,
		"speed": MAX_SPEED, "throttle": MAX_SPEED, "walk_x": WALK_LIMIT + 0.1,
		"walk_z": WALK_LIMIT + 0.1, "walk_yaw": PI + 0.001, "look": MAX_LOOK,
		"selected": 2, "prepared": 7, "surveyed": 7, "completed_site": 2
	}
	if data.size() != bounds.size() + 3 + int(data.has("flight_pose")) or not data.get("operation") is Dictionary:
		return false
	# The earliest checkpoints saved only the requested hover clearance.
	# New flights also retain actual world height, pitch and bank.
	if data.has("flight_pose"):
		var pose: Variant = data.flight_pose
		if data.mode != "flight" or not pose is Array or pose.size() != 3 \
				or not _bounded(pose[0], -2000, 2000) or not _bounded(pose[1], -0.291, 0.291) \
				or not _bounded(pose[2], -0.541, 0.541):
			return false
	for key: String in bounds:
		if typeof(data.get(key)) not in [TYPE_FLOAT, TYPE_INT]:
			return false
		var value := float(data[key])
		if not is_finite(value) or absf(value) > bounds[key]:
			return false
		if key in ["selected", "prepared", "surveyed", "completed_site"] and value != floorf(value):
			return false
		if key in ["selected", "prepared", "surveyed", "altitude", "speed", "throttle"] and value < 0:
			return false
	if data.altitude < MIN_ALTITUDE or Vector2(data.x, data.z).length() > LIMIT + 0.1 or Vector2(data.walk_x, data.walk_z).length() > WALK_LIMIT + 0.1:
		return false
	if data.mode != "flight" and (data.auto or data.throttle != 0 or data.speed != 0):
		return false
	if int(data.surveyed) & ~int(data.prepared):
		return false
	var completed := int(data.completed_site)
	if not data.operation.is_empty():
		return data.mode == "flight" and data.prepared == 0 and data.surveyed == 0 \
			and completed in [-1, int(data.selected)] and _valid_operation(data.operation, completed >= 0)
	return completed == -1 or (completed >= 0 and (int(data.surveyed) & (1 << completed)) != 0)

static func _bounded(value: Variant, low: float, high: float) -> bool:
	return typeof(value) in [TYPE_INT, TYPE_FLOAT] and is_finite(value) and value >= low and value <= high

static func _valid_operation(op: Dictionary, completed: bool) -> bool:
	if op.size() != 12 or op.get("kind") not in ["recon", "strike"] \
			or not op.get("failed") is bool or not op.get("launch") is bool:
		return false
	for id in ["remaining", "clock", "damage", "shields", "hull"]:
		if not _bounded(op.get(id), 0, 1000000000 if id in ["remaining", "clock"] else 1000):
			return false
	if not _bounded(op.get("flight"), 0, 1) or (not op.launch and op.flight != 0):
		return false
	if op.failed != (op.hull <= 0 or op.remaining <= 0) or (op.failed and completed):
		return false
	if op.kind == "recon" and op.launch:
		return false
	if op.kind == "strike" and not op.failed and completed != (op.flight == 1):
		return false
	if not op.get("guards") is Array or op.guards.size() != GUARDS.size():
		return false
	for i in GUARDS.size():
		if not _bounded(op.guards[i], 0, GUARDS[i]) or op.guards[i] != floorf(op.guards[i]):
			return false
	if op.flight == 1 and (op.guards[0] > 0 or op.guards[1] > 0):
		return false
	if not op.get("origin") is Array or op.origin.size() != 3 or not op.get("seekers") is Array or op.seekers.size() > 3:
		return false
	for axis in op.origin:
		if not _bounded(axis, -2000, 2000):
			return false
	for shot in op.seekers:
		if not shot is Array or shot.size() != 7:
			return false
		for j in 6:
			var limit := 2000.0 if j < 3 else 1.001
			if not _bounded(shot[j], -limit, limit):
				return false
		if not _bounded(shot[6], 0, 7) or not is_equal_approx(Vector3(shot[3], shot[4], shot[5]).length(), 1):
			return false
	return true
