extends RefCounted

const Art := preload("res://scripts/industrial_art.gd")
const Discharge := preload("res://scripts/discharge_art.gd")
const AMBER := Color("#ffb444")
const PAINT := Color("#b97e32")
const FRAME := Color("#48525a")
const METAL := Color("#919ea0")

# The datum of a lamp is its lens centre. The support is built down to the
# sampled foundation. Boarding can extinguish a lens without deleting its mast.
static func tower(height: float, buoy := false, terminal := false, normal := Vector3.UP) -> Node3D:
	var key := "lantern:%0.3f:%s:%s:%s" % [height, buoy, terminal, normal]
	var cached := VectorArt.cached_model(key)
	if cached != null:
		return cached
	var art := Art.new()
	var root := Vector3.DOWN * height
	if buoy:
		art.rod(root - Vector3.UP * 0.67, root + Vector3.UP * 0.12, 0.71, Art.SEAL, Art.FRAME, 16, 1.12)
		art.rod(root + Vector3.UP * 0.05, root + Vector3.UP * 0.58, 1.12, PAINT, Art.PAINT, 16, 0.89)
		art.hoop(root + Vector3.UP * 0.12, Vector3.UP, 1.06, 0.136, FRAME, Art.FRAME, 20)
		art.hoop(root + Vector3.UP * 0.53, Vector3.UP, 0.89, 0.068, Art.WHITE, Art.PAINT, 20)
	else:
		# The shoe conforms to the local slope. The mast remains plumb.
		var sole := Basis(Quaternion(Vector3.UP, normal))
		art.box(root, Vector3(1.66, 0.47, 1.66), FRAME, 0.106, sole)
		art.box(root + normal * 0.27, Vector3(1.48, 0.17, 1.48), METAL, 0.05, sole, Art.STEEL)
		for x: float in [-0.57, 0.57]:
			for z: float in [-0.57, 0.57]:
				var foot := root + sole * Vector3(x, 0.33, z)
				art.rod(foot, foot + normal * 0.091, 0.069, Art.SEAL, Art.FRAME, 6)
	var width := 0.325 if terminal else 0.243
	art.rod(root + Vector3.UP * 0.30, Vector3.DOWN * 0.59, width * 1.52, FRAME, Art.STEEL, 12, width)
	art.rod(root + Vector3.UP * 0.06, root + Vector3.UP * 0.86, 0.59, PAINT, Art.PAINT, 12, width * 1.45)
	if terminal:
		# Load-bearing truss around the conduit. All four chords run
		# uninterrupted through the braces from shoe to head.
		var tiers := ceili((height - 1.65) / 2.3)
		for i in 4:
			var right := Vector3.RIGHT.rotated(Vector3.UP, i * PI * 0.5 + PI * 0.25)
			var next := right.rotated(Vector3.UP, PI * 0.5)
			var foot := root + right * 0.77 + Vector3.UP * 0.33
			var end := right * 0.52 - Vector3.UP * 0.68
			art.rod(foot, end, 0.089, METAL, Art.STEEL, 8)
			for bay in tiers:
				var a := float(bay) / tiers
				var b := float(bay + 1) / tiers
				var left := foot.lerp(end, a)
				var far := foot.lerp(end, b)
				var axis := far - right * Vector2(far.x, far.z).length()
				var beyond := axis + next * Vector2(far.x, far.z).length()
				art.rod(left, beyond, 0.047, FRAME, Art.STEEL, 6)
				art.rod(far, beyond, 0.066, PAINT if bay % 3 == 0 else FRAME, Art.PAINT, 6)
	else:
		art.rod(root + Vector3.UP * 0.80, root + Vector3.UP * 1.09, 0.44, METAL, Art.STEEL, 12)
	for i in 3:
		var ring := Vector3.DOWN * (0.55 + i * 0.182)
		art.rod(ring, ring + Vector3.DOWN * 0.058, 0.62 - i * 0.053, FRAME, Art.STEEL, 12)
	art.rod(Vector3.DOWN * 0.68, Vector3.DOWN * 0.392, 0.60, PAINT, Art.PAINT, 12, 0.76)
	art.rod(Vector3.DOWN * 0.41, Vector3.UP * 0.42, 0.548, Art.SEAL, Art.FRAME, 16)
	art.rod(Vector3.UP * 0.37, Vector3.UP * 0.495, 0.846, Art.IRON, Art.STEEL, 16, 0.80)
	art.rod(Vector3.UP * 0.49, Vector3.UP * 0.665, 0.806, PAINT, Art.PAINT, 16, 0.38)
	art.rod(Vector3.UP * 0.66, Vector3.UP * 0.724, 0.31, FRAME, Art.STEEL, 12)
	for i in 6:
		var pin := Vector3.RIGHT.rotated(Vector3.UP, i * TAU / 6.0) * 0.696
		art.rod(pin - Vector3.UP * 0.426, pin + Vector3.UP * 0.446, 0.049, FRAME, Art.STEEL, 6)
	return VectorArt.remember_model(key, art.build())

static func lens() -> Node3D:
	var lamp := VectorArt.cached_model("route_flute")
	if lamp == null:
		var art := Art.new()
		for i in 5:
			var base := Vector3.UP * (0.145 * i - 0.36)
			var tint := Color("#fff0b3") if i == 2 else AMBER if i != 0 and i != 4 else Color("#d17a27")
			art.rod(base, base + Vector3.UP * 0.128, 0.657, tint, Art.LIGHT, 18, 0.601)
		lamp = VectorArt.remember_model("route_flute", art.build())
	lamp.add_child(Discharge.glow(AMBER, 3.65, 0.08))
	return lamp

static func drive(lamp: Node3D, time: float, gain: float) -> void:
	Discharge.drive(lamp.get_child(1), time, gain)
