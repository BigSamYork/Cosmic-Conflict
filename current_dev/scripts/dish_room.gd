extends Node3D

const Wash := preload("res://scripts/dish_wash.gd")
const Hand := preload("res://scripts/dish_hand.gd")
const Model := preload("res://scripts/dish_model.gd")
const Counter := preload("res://scripts/dish_counter.gd")
const REST := Vector3(0.225,1.057,0.148)
const HOLD := Vector3(0.0,1.094,0.045)

var camera := Camera3D.new()
var plates: Array[Node3D] = []
var left := Hand.new()
var right := Hand.new()
var sponge := Node3D.new()
var counter := Counter.new()
var _job: Wash
var _paint := Model.finish()
var _dishes: Array[ShaderMaterial] = []
var _masks: Array[ImageTexture] = []
var _crumbs := []
var _bubbles := MultiMesh.new()
var _foam := MultiMeshInstance3D.new()
var _beads := PackedVector4Array()
var _next := 0
var _last := 0.0
var _seed := RandomNumberGenerator.new()
var _time := 0.0
var _zoom := 0.0
var _rest := 0.0
var _finished := false

func build(job: Wash) -> void:
	_job = job
	_seed.seed = 0xC06F
	_lighting()
	add_child(counter)
	counter.build(_paint)
	add_child(left)
	add_child(right)
	left.build(true, _paint)
	right.build(false, _paint)
	_sponge()
	for i in Wash.ORDERS:
		_dish(job.plates[i])
	_suds()
	advance(0)

func _lighting() -> void:
	add_child(camera)
	camera.near = 0.018
	camera.far = 12
	camera.make_current()
	var environment := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var view := ShaderMaterial.new()
	view.shader = preload("res://shaders/sky.gdshader")
	view.set_shader_parameter("cloud_atlas",preload("res://assets/ground/sector_sky.png"))
	view.set_shader_parameter("planet_visibility",0.0)
	env.sky.sky_material = view
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#acbed3")
	env.ambient_light_energy = 0.42
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.81
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.glow_enabled = VectorArt.graphics_quality > 0
	env.glow_intensity = 0.49
	env.glow_hdr_threshold = 1.12
	environment.environment = env
	add_child(environment)
	var key := DirectionalLight3D.new()
	key.basis = Basis.looking_at(Vector3(0.37,-1.0,0.26))
	key.light_color = Color("#ffdfb9")
	key.light_energy = 0.72
	key.shadow_enabled = VectorArt.graphics_quality > 0
	key.shadow_bias = 0.021
	key.directional_shadow_max_distance = 2.0
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	add_child(key)
	for i in 2:
		var lamp := OmniLight3D.new()
		lamp.position = Vector3(0.59 if i else -0.46,1.39,-0.26)
		lamp.omni_range = 0.91
		lamp.light_color = Color("#7adce4") if i else Color("#ff9b42")
		lamp.light_energy = 0.33 if i else 0.28
		add_child(lamp)

func _dish(order: Wash.Plate) -> void:
	var plate := Node3D.new()
	var china := Model.new()
	china.plate()
	var material := _paint.duplicate() as ShaderMaterial
	var mask := ImageTexture.create_from_image(order.image())
	material.set_shader_parameter("residue",mask)
	_masks.append(mask)
	_dishes.append(material)
	plates.append(plate)
	add_child(plate)
	china.mount(plate,material,"GlazedStoneware")
	var scraps: Array[Node3D] = []
	for p: Vector2 in order.centers:
		var food := Model.new()
		for j in 8:
			var angle := _seed.randf() * TAU
			var at := Vector3(cos(angle),0,sin(angle)) * _seed.randf_range(0.003,0.016)
			var color: Color = [Color("#882b12"), Color("#91822e"), Color("#d1832a"), Color("#d8ba68")][j%4]
			if j % 2 == 0:
				food.box(at,Vector3(0.009,0.004,0.004),color,0.0015,Basis(Vector3.UP,angle),Model.CLOTH)
			else:
				food.oval(at,Vector3(0.0037,0.0028,0.0031),color,Model.GLASS,Basis.IDENTITY,8,5)
		var bits := food.mount(plate,_paint,"Scraps")
		bits.position = Vector3(p.x,0.0118,p.y)
		scraps.append(bits)
	_crumbs.append(scraps)
	_scraps(plates.size()-1,order,0.0)

func _scraps(index: int, order: Wash.Plate, rinse: float) -> void:
	for j in order.centers.size():
		var bits: Node3D = _crumbs[index][j]
		var amount := smoothstep(0.0,0.75,order.residue(order.centers[j])) * (1.0 - rinse)
		bits.scale = Vector3.ONE * maxf(0.001,amount)
		bits.visible = amount > 0.08

func _sponge() -> void:
	add_child(sponge)
	var foam := Model.new()
	foam.box(Vector3(0,0.017,0),Vector3(0.101,0.030,0.087),Color("#f7b73c"),0.009,Basis.IDENTITY,Model.FOAM)
	foam.box(Vector3(0,0.003,0),Vector3(0.100,0.007,0.086),Color("#19735c"),0.003,Basis.IDENTITY,Model.FOAM)
	for side: float in [-1.0,1.0]:
		for j in 16:
			var p := Vector3(0.047 * side,_seed.randf_range(0.010,0.026),_seed.randf_range(-0.037,0.037))
			foam.oval(p,Vector3(0.0038,0.002,0.003),Color("#ffcd5c"),Model.FOAM,Basis.IDENTITY,6,4)
	foam.mount(sponge,_paint,"ScouringPad")

func _suds() -> void:
	var bead := SphereMesh.new()
	bead.radius = 1.0
	bead.height = 2.0
	bead.radial_segments = 8
	bead.rings = 4
	var soap := ShaderMaterial.new()
	soap.shader = preload("res://shaders/galley_water.gdshader")
	soap.set_shader_parameter("bubble",true)
	bead.material = soap
	_bubbles.transform_format = MultiMesh.TRANSFORM_3D
	_bubbles.mesh = bead
	_bubbles.instance_count = 138
	_beads.resize(_bubbles.instance_count)
	_foam.multimesh = _bubbles
	_foam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_foam)

func _froth(carrier: Transform3D, rinse: float) -> void:
	_foam.visible = _job.stage == Wash.SCRUB or _job.stage == Wash.RINSE
	if not _foam.visible:
		return
	_foam.transform = carrier
	var running := _job.stage == Wash.RINSE and rinse > 0.05 and rinse < 1
	if (_job.rubbing or running) and _time > _last + 0.023:
		_last = _time
		for i in 4:
			var center := Vector2(-0.046,-0.022) if running else _job.sponge
			var spread := _seed.randf_range(0.009,0.049) if running else _seed.randf_range(0.032,0.062)
			var p := (center + Vector2.from_angle(_seed.randf() * TAU) * spread).limit_length(0.121)
			_beads[_next] = Vector4(p.x,p.y,_time,_seed.randf_range(0.0019,0.0063))
			_next = (_next + 1) % _beads.size()
	var count := 0
	for bead in _beads:
		var age := _time - bead.z
		if bead.w == 0 or age >= 1.2:
			continue
		var radius := bead.w * (1.0 - smoothstep(0.62,1.2,age)) * (1.0 - smoothstep(0.64,1.0,rinse))
		var jump := 0.019 * sin(PI * minf(1.0,age * 3.4)) if running else 0.0
		var point := Vector3(bead.x,0.0115 + 0.5 * radius + jump,bead.y + age * 0.009)
		_bubbles.set_instance_transform(count,Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * radius),point))
		count += 1
	_bubbles.visible_instance_count = count

func stack_point(clean: bool) -> Vector3:
	var n := _job.completed if clean else Wash.ORDERS - _job.completed - 1
	return (Counter.DRAIN if clean else Counter.DIRTY) + Vector3.UP * n * Counter.STRIDE

func project(screen: Vector2, plate: Transform3D) -> Vector2:
	var ray := camera.project_ray_normal(screen)
	var origin := camera.project_ray_origin(screen)
	var surface := Plane(plate.basis.y, plate.origin + plate.basis.y * 0.011)
	var hit: Variant = surface.intersects_ray(origin,ray)
	if hit == null:
		return Vector2.INF
	var local: Vector3 = plate.affine_inverse() * hit
	return Vector2(local.x,local.z)

func _camera() -> void:
	var focus := Vector3(0,1.025,-0.017).lerp(HOLD + Vector3.UP * 0.01,_zoom)
	camera.position = Vector3(0,1.612,0.448).lerp(Vector3(0,1.539,0.278),_zoom)
	camera.look_at(focus)
	var window := get_viewport().get_visible_rect().size
	var ratio := window.x / maxf(1.0,window.y)
	var angle := lerpf(55.5, 50.5, _zoom)
	camera.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(angle) * 0.5) * maxf(1.0,16.0 / (9.0 * ratio))))

func advance(delta: float) -> void:
	_time += delta
	if _job.stage == Wash.DONE:
		if _finished:
			return
		_finished = true
		_zoom = 0.0
		_camera()
		_foam.hide()
		for j in Wash.ORDERS:
			var clean := j < _job.completed
			var place := Counter.DRAIN + Vector3.UP * Counter.STRIDE * j if clean else Counter.DIRTY + Vector3.UP * Counter.STRIDE * (Wash.ORDERS - j - 1)
			plates[j].transform = Transform3D(Basis.IDENTITY,place)
			_dishes[j].set_shader_parameter("rinse",float(clean))
			_dishes[j].set_shader_parameter("flow",0.0)
			_scraps(j,_job.plates[j],float(clean))
		_hands(plates[0].transform,0.0,0.0,0.0)
		counter.flow(_time,0.63,0.871)
		return
	var i := _job.completed
	var t := _job.stage_time
	var lift := 1.0
	var reach := 1.0
	var rinse := 0.0
	var rinse_flow := 0.0
	var drop := 0.0
	var contact := 0.0
	match _job.stage:
		Wash.PICK:
			lift = 0.0
			reach = 0.0
		Wash.LIFT:
			var u := t / Wash.LIFT_TIME
			reach = smoothstep(0.0,0.32,u)
			lift = smoothstep(0.28,0.98,u)
			contact = smoothstep(0.63,1.0,u)
		Wash.SCRUB:
			contact = 1.0
		Wash.RINSE:
			var u := t / Wash.RINSE_TIME
			contact = 1.0 - smoothstep(0.0,0.35,u)
			rinse_flow = smoothstep(0.09,0.38,u) * (1.0 - smoothstep(0.72,0.99,u))
			rinse = smoothstep(0.27,0.72,u)
		Wash.STACK:
			rinse = 1.0
		Wash.LOWER:
			rinse = 1.0
			var u := t / Wash.LOWER_TIME
			drop = smoothstep(0.01,0.69,u)
			reach = 1.0 - smoothstep(0.70,1.0,u)
	_zoom = contact
	_rest = move_toward(_rest, smoothstep(0.33,0.71,_job.idle), delta * 6.5)
	_camera()
	var offset := stack_point(false).lerp(HOLD, lift).lerp(stack_point(true), drop)
	offset.y += 0.049 * sin(PI * lift) + 0.071 * sin(PI * drop)
	offset += Vector3(-0.108,-0.04,-0.105) * rinse_flow
	var held := lift * (1.0 - drop)
	var angles := Vector3(0.258 * held - 0.177 * rinse_flow,0.0,0.039 * sin(3.6*t) * rinse_flow)
	var carrier := Transform3D(Basis.from_euler(angles),offset)
	for j in Wash.ORDERS:
		if i != j:
			plates[j].position = (Counter.DRAIN + Vector3.UP * j * Counter.STRIDE if j < i
				else Counter.DIRTY + Vector3.UP * (Wash.ORDERS - j - 1) * Counter.STRIDE)
			plates[j].basis = Basis.IDENTITY
		else:
			plates[j].transform = carrier
	var order := _job.plates[i]
	_dishes[i].set_shader_parameter("seconds",_job.elapsed)
	_dishes[i].set_shader_parameter("rinse",rinse)
	_dishes[i].set_shader_parameter("flow",rinse_flow)
	var update_food := order.dirty or _job.stage == Wash.RINSE
	if order.dirty:
		_masks[i].update(order.image())
	if update_food:
		_scraps(i,order,rinse)
	_froth(carrier,rinse)
	_hands(carrier, reach, lift, contact, rinse_flow)
	counter.flow(_time,0.63 + rinse_flow,lerpf(0.871,1.069,rinse_flow))

func _hands(carrier: Transform3D, reach: float, lift: float, contact: float, rinse_flow := 0.0) -> void:
	var rest := Transform3D(Basis.from_euler(Vector3(-0.15,-0.54,0.24)),Vector3(-0.24,1.069,0.276))
	var grip := Transform3D(Basis.from_euler(Vector3(0,-1.10,0.20)),Vector3(-0.202,-0.021,0.103))
	var angle := Transform3D(Basis(Vector3.UP, (1.0 - lift) * 0.49 + rinse_flow * 0.48),Vector3.ZERO)
	left.pose(rest.interpolate_with(carrier * angle * grip, reach), reach)
	var pressure := _job.pressure
	var at := _job.sponge
	var height := 0.0115 + 0.019 * (1.0 - pressure)
	var brush := carrier * Transform3D(Basis(Vector3.UP, 0.68 - at.x * 1.7),Vector3(at.x,height,at.y))
	brush = brush.translated_local(Vector3.BACK * 0.011)
	brush = brush.interpolate_with(Transform3D(Basis.from_euler(Vector3(0.10,0.41,-0.14)),Vector3(0.183,1.177,0.094)),_rest)
	var away := Transform3D(Basis.from_euler(Vector3(-0.14,0.60,0.07)), REST + Vector3.UP * sin(_time * 2.36) * 0.0027)
	sponge.transform = away.interpolate_with(brush,contact)
	sponge.scale.y = 1.0 - 0.18 * pressure
	var hand := sponge.transform.orthonormalized() * Transform3D(Basis.IDENTITY,Vector3(0,0.065 - pressure * 0.006,0.151))
	right.pose(hand, 0.84 + pressure * 0.16)
