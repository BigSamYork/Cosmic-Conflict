extends MeshInstance3D
## The left hand cradles each instrument; its working part has a separate pivot.
const Art := preload("res://scripts/industrial_art.gd")
const Gear := preload("res://scripts/cantina_headgear.gd")
const BRASS := Color("#b48248")
const FACE := Color("#162832")
const ACTIVITIES := {
	"Old Fen": "Compass", "Commander Rix Halen": "CrewRoll", "Kiln Ro": "PressureValve",
	"Pax Berg": "ColdTrap", "Volt Hsu": "Shortwave", "Moss Ivo": "Seedling",
	"Tarn Pike": "Impeller", "Orr Flint": "SunMirror"
}
var moving: MeshInstance3D
var activity: String
const BUTTON := Vector3(63, 14, -6)
var roster: Array[MeshInstance3D] = []
var _readouts: Array[Label3D] = []
var _last_count := -1
var confirmed := 0
var travel := 0.

func fit(guest: String, sector: String) -> void:
	activity = ACTIVITIES[guest]
	name = activity
	scale = Vector3.ONE / preload("res://scripts/cantina_landmarks.gd").PX
	var light: Color = SectorCatalog.ACCENTS.get(sector, Color("#f8c269"))
	var h := Art.new()
	var m := Art.new()
	var pivot := Vector3(0, 2, -24)
	match activity:
		"Compass", "PressureValve", "Impeller":
			h.rod(Vector3.BACK * 23, Vector3.FORWARD * 18, 49, Art.IRON, Art.STEEL, 32)
			h.hoop(Vector3.FORWARD * 18, Vector3.FORWARD, 46, 5, BRASS)
			h.rod(Vector3.FORWARD * 18, Vector3.FORWARD * 20, 41, FACE, Art.GLASS, 32)
			for j in 24:
				var p := Vector3(cos(j * TAU / 24), sin(j * TAU / 24), 0.)
				h.rod(p * 39 + pivot, p * (29 if j % 6 == 0 else 34) + pivot, 1.4, Art.WHITE)
			if activity == "Compass":
				h.hoop(Vector3.UP * 58, Vector3.FORWARD, 12, 3, BRASS)
				m.triangle(Vector3(-6, 0, 0), Vector3.UP * 35, Vector3(6, 0, 0), light, Vector3.FORWARD, Art.LIGHT)
				m.triangle(Vector3(-6, 0, 0), Vector3.DOWN * 32, Vector3(6, 0, 0), Art.WHITE, Vector3.FORWARD)
			elif activity == "PressureValve":
				m.hoop(Vector3.ZERO, Vector3.FORWARD, 31, 5, Color("#b34527"))
				for j in 4:
					m.rod(Vector3.ZERO, Vector3.UP.rotated(Vector3.BACK, j * PI / 2.) * 31, 4., BRASS)
				m.rod(Vector3(0, 30, 0), Vector3(0, 30, -13), 6., Art.ALLOY)
			else:
				for j in 5:
					var angle := j * TAU / 5.
					m.oval(Vector3.UP.rotated(Vector3.BACK, angle) * 20, Vector3(9, 17, 3),
						Color("#65a6ae"), Art.STEEL, Basis(Vector3.BACK, angle + .49))
			m.rod(Vector3.ZERO, Vector3.FORWARD * 7, 7, BRASS)
		"ColdTrap", "Seedling":
			for y in [-37., 43.]:
				h.rod(Vector3.UP * y, Vector3.UP * (y + 11.), 39, BRASS, Art.STEEL, 22)
			for x in [-34, 34]:
				h.rod(Vector3(x, -34, 0), Vector3(x, 49, 0), 4, Art.ALLOY)
			pivot = Vector3(0, -26, 0)
			if activity == "ColdTrap":
				m.rod(Vector3.ZERO, Vector3.UP * 68., 28., Color("#397d99"), Art.GLASS, 20)
				for j in 9:
					var at := Vector3(24, 0, 0).rotated(Vector3.UP, j * TAU / 9.)
					m.rod(at, at + Vector3.UP * 67., 5., light if j % 3 == 0 else Art.ALLOY)
			else:
				m.rod(Vector3.ZERO, Vector3.UP * 61., 2., Color("#b4d395"))
				for j in 5:
					var s := 1. if j % 2 else -1.
					m.oval(Vector3(11 * s, 12 + j * 10, 0), Vector3(8, 17, 5), Color("#72bc6c"),
						Art.PAINT, Basis(Vector3.BACK, -.8 * s))
				m.oval(Vector3.UP * 60., Vector3(8, 8, 7), light, Art.LIGHT)
		"SunMirror":
			h.box(Vector3.DOWN * 20, Vector3(86, 43, 48), Art.IRON, 5.)
			h.hoop(Vector3.UP * 19, Vector3.FORWARD, 44, 4, BRASS)
			pivot = Vector3.UP * 19
			m.rod(Vector3.BACK * 3, Vector3.FORWARD * 4, 36., Art.ALLOY, Art.GLASS, 24)
			m.hoop(Vector3.FORWARD * 4, Vector3.FORWARD, 35, 3, BRASS)
			m.rail(Vector3(-16, -20, -5), Vector3(9, 28, -5), Vector2(6, 2), light, Art.LIGHT)
		"CrewRoll":
			_roll_call(h, m)
			pivot = BUTTON
		"Shortwave":
			h.box(Vector3.ZERO, Vector3(105, 94, 41), Art.IRON, 9.)
			h.box(Vector3(0, 8, -21), Vector3(88, 54, 5), FACE, 2.)
			h.rod(Vector3(37, 46, 0), Vector3(55, 123, 0), 3, Art.ALLOY)
			for j in 11:
				h.rod(Vector3(7*j-35, 29, -24), Vector3(7*j-35, 22, -24), 1., Art.WHITE)
			pivot = Vector3(0, -13, -26)
			m.rod(Vector3.ZERO, Vector3.UP * 42, 2., light, Art.LIGHT)
			h.rod(Vector3(34, -28, -20), Vector3(34, -28, -32), 11., BRASS)
	# The blue assay strip is also the subject of the recorded inspection line.
	h.rail(Vector3(-19, -18, -35), Vector3(16, -18, -35), Vector2(6, 4), Color("#67bcff"), Art.LIGHT)
	mesh = h.mesh()
	material_override = Gear.finish()
	moving = m.instance(material_override)
	moving.position = pivot
	add_child(moving)

func _roll_call(h: Art, button: Art) -> void:
	h.box(Vector3(0, 11, 0), Vector3(116, 112, 46), Art.IRON, 8.)
	h.rod(BUTTON - Vector3.RIGHT*10., BUTTON, 15., Art.SEAL)
	button.rod(Vector3.LEFT*4., Vector3.RIGHT*7., 11., Art.SAFETY)
	# Rix reads the inclined visor-side display; the public face repeats the tally.
	for front: bool in [true, false]:
		var basis := Basis(Vector3.UP, PI) if front else Basis(Vector3.RIGHT, -.68)
		var at := Vector3(0, 22, -25) if front else Vector3(0, 46, 30)
		h.box(at, Vector3(107, 78, 10), Art.SEAL, 4., basis)
		h.box(at + basis.z*5., Vector3(98, 70, 2), FACE, 1., basis)
		var display := Label3D.new()
		display.basis = basis
		display.position = at + basis * Vector3(0, 21, 8)
		display.pixel_size = .46
		display.font_size = 34
		display.outline_size = 0
		add_child(display)
		_readouts.append(display)
		for i in 6:
			var point := at + basis * Vector3(15*i - 37.5, -4, 8)
			h.oval(point, Vector3(5, 5, 2), Art.IRON, Art.FRAME, basis)
			h.box(point - basis.y*10., Vector3(12, 8, 3), Art.IRON, 1., basis)
			var mark := Art.new()
			mark.oval(point + basis.z*2., Vector3(5, 5, 2), Color("#51ffc3"), Art.LIGHT, basis)
			mark.box(point + basis * Vector3(0, -10, 2), Vector3(12, 8, 3), Color("#51ffc3"), 1., basis, Art.LIGHT)
			var badge := mark.instance(Gear.finish())
			add_child(badge)
			roster.append(badge)

func tally(t: float, reduced: bool) -> void:
	var cycle := fposmod(t, 5.2)
	var stroke := fposmod(cycle, .65)
	travel = 0. if reduced or cycle >= 3.9 else smoothstep(.09,.27,stroke) * (1.-smoothstep(.36,.54,stroke))
	moving.position = BUTTON - Vector3.RIGHT * travel * 5.
	confirmed = 6 if reduced else clampi(floori((cycle + .38) / .65), 0, 6)
	if confirmed == _last_count:
		return
	_last_count = confirmed
	for i in roster.size():
		roster[i].visible = i % 6 < confirmed
	for label in _readouts:
		label.text = "ALL CLEAR" if confirmed == 6 else "CREW %d/6" % confirmed
		label.modulate = Color("#6fffd9") if confirmed == 6 else Color("#ffdb8c")

func work(t: float, free: float, inspect: float, reduced: bool) -> Vector3:
	var wave := sin(1.45 * t)
	var stroke := smoothstep(.1, .88, wave)
	# These offsets move the old pinch grip onto the physical control instead
	# of sweeping a probe through the space between the two hands.
	var grip := Vector3.ZERO
	match activity:
		"Compass":
			moving.rotation.z = (.73 * sin(1.4 * t) + .06 * sin(t * 8.)) * free
			grip = Vector3(58., 4., -22.)
		"PressureValve":
			moving.rotation.z = -1.38 * stroke * free
			grip = Vector3(66., -23., 5.) - Vector3(30. * sin(-moving.rotation.z), 30. * (1. - cos(moving.rotation.z)), 0.)
		"ColdTrap":
			moving.rotation.y = 1.84 * wave * free
			grip = Vector3(44. + 16. * wave * free, -4., -11.)
		"Shortwave":
			moving.rotation.z = .75 * sin(t * 3. + sin(t * 4.)) * free
			grip = Vector3(32., -83., 4.)
		"Seedling":
			moving.rotation.z = .11 * wave * free
			grip = Vector3(49., -5., -10.)
		"Impeller":
			moving.rotation.z = 0. if reduced else 3. * t - 2. * cos(t)
			grip = Vector3(35., -28. - 34. * pow(stroke, 4) * free, 3.)
		"SunMirror":
			moving.rotation.y = 1.03 * wave * free
			grip = Vector3(66. - 36. * cos(moving.rotation.y), -36., -29. + 36. * sin(moving.rotation.y))
	return grip.lerp(Vector3(65., -73., 9.), inspect)
