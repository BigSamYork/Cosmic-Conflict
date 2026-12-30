extends Node3D
## One set of local-space effects per room, reused for each accident.
## The flight of the drops is sampled by age, including after a resume.
const Job := preload("res://scripts/cantina_shift_rules.gd")
const Walker := preload("res://scripts/cantina_walker.gd")
const Service := preload("res://scripts/cantina_service.gd")
const GRAVITY := Vector3.DOWN * 4.905
const IMPACT := 0.206
const SHATTER := Vector3(-0.045, 0.023, 0.047)
const DROP_COUNT := 53
const SHARDS := 13
const FOAM := Color("#fff0c8")
const GOLD := Color("#e88e1f")
const STEW := Color("#ee671c")

var _guest: Walker
var _load := 0
var _reduced := false
var _stain := ShaderMaterial.new()
var _bowl: MeshInstance3D
var _mug: MeshInstance3D
var _broth: MultiMesh
var _ale: MultiMesh
var _china: MultiMesh
var _tray := Transform3D.IDENTITY
var _jug := Vector3.ZERO
var _plate := Vector3.ZERO

func setup(material: Material) -> void:
	_stain.shader = preload("res://shaders/cantina_splash.gdshader")
	_stain.set_shader_parameter("flecks", FleetArt.HULL_GRIME)
	var kit := Service.new()
	kit._bowl(Vector3.ZERO, true)
	_bowl = kit.instance(material)
	add_child(_bowl)
	kit = Service.new()
	kit._mug(Vector3.ZERO, true)
	_mug = kit.instance(material)
	add_child(_mug)
	var drop := IndustrialArt.new()
	drop.oval(Vector3.ZERO, Vector3.ONE, Color.WHITE, drop.GLASS, Basis.IDENTITY, 7, 5)
	var bead := drop.mesh()
	_broth = _batch(material, bead, DROP_COUNT)
	_ale = _batch(material, bead, DROP_COUNT)
	_china = _batch(material, _fragment(), SHARDS)
	# The china pattern lives on the mesh, unlike the tinted drops.
	for i in SHARDS:
		_china.set_instance_color(i, Color.WHITE)
	hide()

func _batch(material: Material, shape: ArrayMesh, count: int) -> MultiMesh:
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.use_colors = true
	batch.mesh = shape
	batch.instance_count = count
	batch.visible_instance_count = 0
	# The first visible batch can already be in flight after a reload.
	batch.custom_aabb = AABB(Vector3(-1.6, -1.5, -1.35), Vector3(3.2, 2.35, 2.3))
	var cloud := MultiMeshInstance3D.new()
	cloud.multimesh = batch
	cloud.material_override = material
	cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(cloud)
	return batch

func _fragment() -> ArrayMesh:
	# A piece of the actual china pattern, with the turquoise stripe, raised
	# rim, undecorated inner face and an irregular broken edge at the foot.
	var h := IndustrialArt.new()
	var base := Vector3(0.009, -0.031, -0.009)
	var under := base + Vector3.BACK * 0.006
	for i in 3:
		var x := -0.031 + i * 0.02
		var a := Vector3(x, 0.018, -x * x * 6.0)
		var b := Vector3(x + 0.02, 0.018, -pow(x + 0.02, 2) * 6.0)
		h.triangle(base, a, b, Service.CHINA, Vector3.FORWARD)
		h.triangle(under, a, b, Service.CHINA, Vector3.BACK)
		if i == 0:
			h.triangle(base, a, under, Service.CHINA, Vector3.LEFT)
		if i == 2:
			h.triangle(base, b, under, Service.CHINA, Vector3.RIGHT)
		h.rod(a, b, 0.004, Service.CHINA, h.PAINT, 7)
		h.rod(a.lerp(base, 0.23), b.lerp(base, 0.23), 0.003, Service.BAND, h.PAINT, 7)
	return h.mesh()

func begin(walker: Walker, loadout: int, camera: Camera3D, tray: Transform3D, reduced: bool) -> void:
	clear()
	_guest = walker
	_load = loadout
	_reduced = reduced
	var forward := (walker.global_position - camera.global_position).slide(Vector3.UP).normalized()
	if forward.is_zero_approx():
		forward = Vector3.FORWARD
	# Positive Z points away from the jacket, back towards the runner.
	var at := walker.global_position + Vector3.UP * 1.292 * walker.scale.y - forward * 0.203
	global_transform = Transform3D(Basis.looking_at(forward), at)
	_tray = global_transform.affine_inverse() * tray
	var pair := loadout == Job.EMPTIES or loadout == (Job.SOUP | Job.ALE)
	_plate = _tray * Vector3(-0.064 if pair else 0.0, 0, -0.015)
	_jug = _tray * Vector3(0.124 if pair else 0.0, 0, -0.011)
	if loadout != Job.EMPTIES:
		_stain.set_shader_parameter("voyager", walker.visitor != null)
		_stain.set_shader_parameter("stew", bool(loadout & Job.SOUP))
		_stain.set_shader_parameter("ale", bool(loadout & Job.ALE))
		_guest.stain(_stain)
	show()

func clear() -> void:
	if _guest != null:
		_guest.stain(null)
		_guest = null
	_broth.visible_instance_count = 0
	_ale.visible_instance_count = 0
	_china.visible_instance_count = 0
	hide()

func sample(seconds: float) -> void:
	var dirty := _load == Job.EMPTIES
	_bowl.visible = (dirty or (_load & Job.SOUP)) and seconds < (IMPACT if dirty else 1.27)
	_mug.visible = (dirty or (_load & Job.ALE)) and seconds < 1.27
	if _bowl.visible:
		_loose(_bowl, _plate, seconds, -1.0, dirty)
	if _mug.visible:
		_loose(_mug, _jug, seconds, 1.0, false)
	if dirty:
		_break_up(seconds - IMPACT)
	else:
		_stain.set_shader_parameter("seconds", seconds)
		if _load & Job.SOUP:
			_spray(_broth, _plate + _tray.basis.y * 0.056, seconds, false)
		if _load & Job.ALE:
			_spray(_ale, _jug + _tray.basis.y * 0.137, seconds, true)

func _loose(piece: MeshInstance3D, start: Vector3, time: float, side: float, breaks: bool) -> void:
	var energy := 0.24 if _reduced else 1.0
	var t := minf(time, IMPACT)
	var dest := SHATTER if breaks else Vector3(0.255 * side, -0.162, 0.192)
	var lift := 0.14 if breaks else 0.071
	var at := start.lerp(dest, t / IMPACT) + Vector3.UP * lift * energy * sin(PI * t / IMPACT)
	if time > IMPACT:
		var fall := time - IMPACT
		at += Vector3(side * energy * 0.63, -0.62, 0.21) * fall + GRAVITY * fall * fall
		at.y = maxf(at.y, -global_position.y + 0.062)
	var tumble := minf(time, 0.649) * energy
	piece.basis = Basis.from_euler(Vector3(-7.12, 2.09, -4.5 * side) * tumble) * _tray.basis
	piece.scale *= 1.0 - 0.98 * smoothstep(0.89, 1.27, time)
	piece.position = at

func _spray(batch: MultiMesh, start: Vector3, seconds: float, foam: bool) -> void:
	var visible_count := 0
	var count := 10 if _reduced else DROP_COUNT
	var spread := 0.38 if _reduced else 1.0
	for i in count:
		var phase := i * 2.39996 + (1.32 if foam else 0.0)
		var seed := fposmod(0.142 + i * 0.7162, 1.0)
		var delay := fposmod(i * 0.193, 0.107)
		var t := seconds - delay
		if t < 0:
			continue
		var flight := IMPACT * (0.73 + seed * 0.49)
		var x := 0.035 if foam else -0.035
		var spot := Vector3(x + 0.104 * cos(phase), 0.088 * sin(phase), 0.018)
		var velocity := Vector3((0.4 + seed) * cos(phase), 0.9 + 1.75 * sin(phase), 0.078 + 0.413 * seed) * spread
		var travel := maxf(0.0, t - flight)
		var at := spot + velocity * travel + GRAVITY * travel * travel
		var motion := velocity + 2.0 * GRAVITY * travel
		if t < flight:
			var w := t / flight
			var lift := Vector3.UP * (0.052 + seed * 0.115) * spread
			at = start.lerp(spot, w) + lift * sin(PI * w)
			motion = (spot - start + lift * PI * cos(PI * w)) / flight
		if at.y < -global_position.y:
			continue
		var radius := (0.004 + seed * seed * 0.011) * (0.94 if foam else 1.0)
		var stretch := 1.0 + minf(1.87, motion.length() * (0.28 if foam else 0.58))
		var size := Vector3(radius, radius * stretch, radius)
		var tint := (FOAM if i % 3 != 0 else GOLD) if foam else (STEW if i % 4 != 0 else GOLD)
		var axis := Basis(Quaternion(Vector3.UP, motion.normalized())) if not motion.is_zero_approx() else Basis.IDENTITY
		batch.set_instance_transform(visible_count, Transform3D(axis.scaled_local(size), at))
		batch.set_instance_color(visible_count, tint.srgb_to_linear())
		visible_count += 1
	batch.visible_instance_count = visible_count

func _break_up(t: float) -> void:
	if t < 0 or t >= 1.29:
		_china.visible_instance_count = 0
		return
	var count := 6 if _reduced else SHARDS
	var energy := 0.23 if _reduced else 1.0
	var floor_y := -global_position.y + 0.022
	for i in count:
		var angle := i * 2.4
		var seed := fposmod(0.191 + 0.618 * i, 1.0)
		var speed := (1.1 + 0.9 * seed) * energy
		var velocity := Vector3(speed * cos(angle), speed * sin(angle) + 0.57, speed * 0.20)
		# One diminishing bounce after a ballistic fall to the deck.
		var hit := (velocity.y + sqrt(velocity.y * velocity.y + 19.62 * (SHATTER.y - floor_y))) / 9.81
		var at := SHATTER + velocity * minf(t, hit) + GRAVITY * pow(minf(t, hit), 2)
		if t > hit:
			var bounce := minf(t - hit, 0.21)
			at += Vector3(velocity.x * 0.29, 1.03, velocity.z * 0.39) * bounce + GRAVITY * bounce * bounce
		# Each wedge starts with its stripe on the outside of the rim.
		var rim := Basis(Vector3.BACK, angle - PI * 0.5)
		var tumble := Vector3(6.0 + seed * 19.0, angle * seed, 2.1 + i) * minf(t, hit + 0.21) * energy
		var size := Vector3(0.66 + 0.65 * seed, 1.49 - 0.71 * seed, 0.94) * (1.0 - smoothstep(1.0, 1.29, t))
		_china.set_instance_transform(i, Transform3D(rim * Basis.from_euler(tumble).scaled_local(size), at))
	_china.visible_instance_count = count
