extends Node3D
## A regular crossing the canteen. Stride is driven by metres travelled,
## with separate hip, knee and ankle pivots on each side.

const COATS := [Color("#b45525"), Color("#745140"), Color("#334c62"), Color("#946b29")]
const TRIM := Color("#20262d")
const BAND := Color("#ad9170")
const VISOR := Color("#191e2b")
const WARNING := Color("#ff5227")
var hips := Node3D.new()
var chest := Node3D.new()
var head := Node3D.new()
var legs: Array[Node3D] = []
var knees: Array[Node3D] = []
var feet: Array[Node3D] = []
var arms: Array[Node3D] = []

func setup(index: int, material: Material) -> void:
	var coat: Color = COATS[index % COATS.size()]
	var pants := TRIM.lerp(coat, 0.17)
	var trim := coat.darkened(0.30)
	add_child(hips)
	hips.add_child(chest)
	chest.add_child(head)
	head.position = Vector3(0, 0.574, 0)
	var jacket := StageCrew.new()
	jacket._profile(Transform3D.IDENTITY, [
		Vector4(-0.05, 0.208, 0.158, 0.00), Vector4(0.10, 0.182, 0.145, 0.00),
		Vector4(0.26, 0.189, 0.138, 0.00), Vector4(0.43, 0.236, 0.161, 0.00),
		Vector4(0.512, 0.208, 0.128, 0.00), Vector4(0.54, 0.115, 0.107, 0.00)], coat, 16)
	jacket._profile(Transform3D.IDENTITY, [
		Vector4(0.02, 0.208, 0.16, 0.00), Vector4(0.094, 0.192, 0.151, 0.00)], TRIM, 16)
	jacket.rod(Vector3(0, 0.51, 0), Vector3(0, 0.615, 0), 0.145, trim, jacket.FRAME, 16, 0.114)
	jacket.box(Vector3(0, 0.056, -0.161), Vector3(0.11, 0.076, 0.034), BAND, 0.009)
	jacket.box(Vector3(0, 0.31, 0.176), Vector3(0.32, 0.39, 0.17), TRIM, 0.032)
	jacket.box(Vector3(0, 0.32, 0.264), Vector3(0.251, 0.27, 0.03), trim, 0.013)
	jacket.box(Vector3(0, 0.39, 0.283), Vector3(0.123, 0.018, 0.012), WARNING, 0.0, Basis.IDENTITY, jacket.LIGHT)
	for side in [-1, 1]:
		jacket.rail(Vector3(side * 0.073, 0.08, -0.145), Vector3(side * 0.135, 0.50, -0.111), Vector2(0.045, 0.032), TRIM)
		jacket.box(Vector3(side * 0.112, 0.34, -0.135), Vector3(0.135, 0.12, 0.055), trim, 0.018)
		jacket.box(Vector3(side * 0.111, 0.38, -0.166), Vector3(0.104, 0.016, 0.012), WARNING, 0.0, Basis.IDENTITY, jacket.LIGHT)
		jacket.box(Vector3(side * 0.187, 0.035, 0), Vector3(0.092, 0.122, 0.135), TRIM, 0.012)
	chest.add_child(jacket.instance(material))

	var helmet := IndustrialArt.new()
	helmet.oval(Vector3(0, 0.114, 0.0), Vector3(0.131, 0.157, 0.149), TRIM if index % 2 else trim, helmet.FRAME, Basis.IDENTITY, 20, 13)
	helmet.oval(Vector3(0, 0.12, -0.077), Vector3(0.127, 0.10, 0.093), VISOR, helmet.GLASS, Basis.IDENTITY, 20, 12)
	helmet.box(Vector3(0, 0.048, -0.124), Vector3(0.141, 0.085, 0.078), TRIM, 0.021)
	for i in 3:
		helmet.box(Vector3(0, 0.027 + i * 0.016, -0.165), Vector3(0.078, 0.008, 0.012), BAND)
	helmet.cable([Vector3(-0.112, 0.123, -0.128), Vector3(-0.051, 0.126, -0.164), Vector3(0.051, 0.126, -0.164), Vector3(0.112, 0.123, -0.128)], 0.009, Color("#ff953e"), helmet.SIGNAL, 8)
	for side in [-1, 1]:
		helmet.rod(Vector3(0.117 * side, 0.09, 0), Vector3(0.149 * side, 0.09, 0), 0.062, BAND, helmet.STEEL)
		helmet.box(Vector3(0.151 * side, 0.092, 0), Vector3(0.016, 0.075, 0.054), TRIM, 0.006)
	head.add_child(helmet.instance(material))
	for side in [-1, 1]:
		var leg := Node3D.new()
		leg.position = Vector3(0.099 * side, 0, 0)
		hips.add_child(leg)
		legs.append(leg)
		var thigh := IndustrialArt.new()
		thigh.rod(Vector3(0, 0.036, 0), Vector3(0, -0.44, 0), 0.102, pants, thigh.PAINT, 14, 0.078)
		thigh.box(Vector3(side * 0.084, -0.225, 0), Vector3(0.05, 0.168, 0.142), TRIM, 0.018)
		leg.add_child(thigh.instance(material))
		var knee := Node3D.new()
		leg.add_child(knee)
		knee.position = Vector3.DOWN * 0.427
		knees.append(knee)
		var shin := IndustrialArt.new()
		shin.oval(Vector3.ZERO, Vector3(0.081, 0.098, 0.104), TRIM)
		shin.rod(Vector3.ZERO, Vector3(0, -0.404, 0), 0.078, pants, shin.PAINT, 14, 0.068)
		shin.box(Vector3(0, -0.145, -0.045), Vector3(0.124, 0.16, 0.08), trim, 0.02)
		knee.add_child(shin.instance(material))
		var foot := Node3D.new()
		foot.position = Vector3.DOWN * 0.406
		knee.add_child(foot)
		feet.append(foot)
		var boot := IndustrialArt.new()
		boot.box(Vector3(0, -0.031, -0.052), Vector3(0.152, 0.111, 0.261), TRIM, 0.03)
		boot.box(Vector3(0, -0.083, -0.052), Vector3(0.15, 0.037, 0.265), Color("#17181d"), 0.01)
		foot.add_child(boot.instance(material))
		var arm := Node3D.new()
		chest.add_child(arm)
		arm.position = Vector3(0.223 * side, 0.446, 0)
		arms.append(arm)
		var sleeve := IndustrialArt.new()
		var elbow := Vector3(0.032 * side, -0.293, 0.025)
		var wrist := elbow + Vector3(0.012 * side, -0.219, -0.155)
		sleeve.oval(Vector3.ZERO, Vector3(0.089, 0.090, 0.103), trim)
		sleeve.rod(Vector3.ZERO, elbow, 0.083, coat, sleeve.PAINT, 12, 0.064)
		sleeve.rod(elbow * 0.24, elbow * 0.34, 0.084, WARNING, sleeve.LIGHT)
		sleeve.oval(elbow, Vector3(0.072, 0.068, 0.074), trim)
		sleeve.rod(elbow, wrist, 0.064, coat, sleeve.PAINT, 12, 0.053)
		sleeve.rod(elbow.lerp(wrist, 0.73), wrist, 0.064, TRIM, sleeve.FRAME)
		sleeve.oval(wrist + Vector3(0, -0.036, -0.039), Vector3(0.051, 0.081, 0.062), TRIM)
		arm.add_child(sleeve.instance(material))
	scale = Vector3.ONE * (0.96 + 0.021 * index)
	StageArt.shadow(self, Vector3.ZERO, Vector2(0.49, 0.57), 0.84)

func stride(at: Vector2, heading: float, distance: float, eye: Vector2) -> void:
	position = Vector3(at.x, 0, at.y)
	rotation.y = heading
	var step := TAU * distance / 1.54
	var swing := sin(step)
	hips.position.y = 0.93 - 0.067 * swing * swing
	hips.rotation.y = 0.073 * swing
	chest.rotation.y = -0.163 * swing
	head.rotation.y = 0.09 * swing - clampf(at.direction_to(eye).rotated(heading).x, -0.58, 0.58) * (1.0 - smoothstep(0.8, 2.75, at.distance_to(eye)))
	for i in 2:
		var angle := step + PI * i
		legs[i].rotation.x = 0.43 * sin(angle) + 0.047
		knees[i].rotation.x = -0.095 - 0.76 * pow(maxf(0, cos(angle)), 1.4)
		feet[i].rotation.x = -(legs[i].rotation.x + knees[i].rotation.x) * 0.80
		arms[i].rotation.x = -0.32 * sin(angle) - 0.11
