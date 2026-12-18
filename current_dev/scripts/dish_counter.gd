extends Node3D

const Model := preload("res://scripts/dish_model.gd")
const OUTLET := Vector3(-0.154, 1.164, -0.083)
const DRAIN := Vector3(0.437, 1.018, -0.008)
const DIRTY := Vector3(-0.437, 1.018, -0.008)
const STRIDE := 0.015
var _jet := MeshInstance3D.new()
var _water := ShaderMaterial.new()
var _stream := ShaderMaterial.new()

func build(paint: Material) -> void:
	var bench := Model.new()
	bench.bowl()
	for side: float in [-1.0,1.0]:
		bench.box(Vector3(0.65 * side,0.961,-0.041), Vector3(0.77,0.078,0.875), Model.DARK,0.009)
		for i in 7:
			var z := -0.409 + 0.124 * i
			bench.box(Vector3(0.65 * side,0.989,z), Vector3(0.764,0.032,0.122),
				Color("#b37650").darkened(i % 3 * 0.05),0.003,Basis.IDENTITY,Model.WOOD)
		bench.box(Vector3(0.65 * side,0.977,0.353), Vector3(0.776,0.068,0.068), Model.COPPER,0.006,Basis.IDENTITY,Model.STEEL)
		_tray(bench, DIRTY if side < 0 else DRAIN, side < 0)
	bench.box(Vector3(0,0.970,-0.34),Vector3(0.541,0.058,0.279),Model.TEAL,0.004)
	bench.box(Vector3(0,0.969,0.30),Vector3(0.543,0.062,0.196),Model.DARK,0.007)
	for i in 10:
		bench.box(Vector3(0,1.000,0.221 + 0.0131 * i), Vector3(0.525,0.004,0.004),Model.IRON,0.001)
	bench.box(Vector3(0,0.976,0.368),Vector3(1.965,0.062,0.044),Model.COPPER,0.006,Basis.IDENTITY,Model.STEEL)
	for i in 18:
		var at := Vector3(-0.965 + i * 0.113,1.005,0.366)
		bench.rod(at,at+Vector3.UP * 0.005,0.006,Model.BRASS,Model.STEEL,6)
	_back(bench)
	_faucet(bench)
	bench.mount(self,paint,"CopperAndSteel")
	_water.shader = preload("res://shaders/galley_water.gdshader")
	var pool := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(0.484, 0.346)
	pool.mesh = plane
	pool.position.y = 0.873
	pool.material_override = _water
	pool.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pool)
	_stream.shader = _water.shader
	_stream.set_shader_parameter("jet", true)
	var tube := CylinderMesh.new()
	tube.top_radius = 0.007
	tube.bottom_radius = 0.005
	tube.height = 1.0
	_jet.mesh = tube
	_jet.material_override = _stream
	_jet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_jet)

func _tray(m: Model, at: Vector3, dirty: bool) -> void:
	var color := Model.COPPER if dirty else Model.TEAL
	m.box(at + Vector3.DOWN * 0.010, Vector3(0.356,0.012,0.375),color,0.005)
	for i in 18:
		var z := -0.1615 + i * 0.019
		m.rod(at + Vector3(-0.162,-0.004,z), at + Vector3(0.162,-0.004,z),0.004,Model.SINK)
	for x: float in [-0.169,0.169]:
		m.rail(at + Vector3(x,-0.001,-0.18),at + Vector3(x,-0.001,0.18),Vector2(0.012,0.014),Model.IRON,Model.STEEL,0.003)
		for z: float in [-0.166,0.166]:
			var pin := at + Vector3(x,0.006,z)
			m.rod(pin, pin + Vector3.UP * 0.004,0.005,Model.BRASS,Model.STEEL,6)
	m.hoop(at + Vector3.UP * 0.001,Vector3.UP,0.145,0.0021,Model.BRASS if dirty else Model.MINT,Model.LIGHT,64)
	m.box(at + Vector3(0,0.001,0.178),Vector3(0.186,0.005,0.011),Model.BRASS if dirty else Model.MINT,0.002,Basis.IDENTITY,Model.LIGHT)

func _faucet(m: Model) -> void:
	var x := OUTLET.x
	var rear := OUTLET.z - 0.190
	m.rod(Vector3(x,0.993,rear),Vector3(x,1.018,rear),0.042,Model.IRON,Model.STEEL,28,0.034)
	m.rod(Vector3(x,1.009,rear), Vector3(x,1.206,rear),0.018,Model.COPPER,Model.STEEL,28,0.013)
	m.elbow(Vector3(x,1.206,rear + 0.095), 0.095, 0.013, Model.COPPER,0,PI)
	for h: float in [1.02,1.027,1.068,1.092,1.205]:
		m.hoop(Vector3(x,h,rear), Vector3.UP,0.018,0.003,Model.BRASS)
	m.rod(OUTLET, Vector3(x,1.206,OUTLET.z),0.018,Model.SINK,Model.STEEL,28,0.013)
	for h: float in [0.001,0.014,0.025]:
		m.hoop(OUTLET + Vector3.UP*h, Vector3.UP,0.017,0.0028,Model.BRASS if h != 0.014 else Model.MINT,Model.STEEL)
	for i in 2:
		var p := Vector3(x + (0.114 if i else -0.114),1.0,rear)
		m.rod(p,p + Vector3.UP*0.047,0.026,Model.COPPER,Model.STEEL,20,0.016)
		m.rod(p + Vector3.UP*0.047,p + Vector3.UP*0.058,0.038,Model.BRASS,Model.STEEL,32)
		m.rod(p + Vector3.UP*0.058,p + Vector3.UP*0.060,0.029, Color("#177e94") if i else Color("#c0532e"))
		m.rod(p + Vector3.UP*0.060,p + Vector3.UP*0.065,0.009,Model.IRON,Model.STEEL,6)
		for j in 12:
			var offset := Vector3.BACK.rotated(Vector3.UP,TAU*j/12)*0.037
			m.rod(p + offset + Vector3.UP*0.048,p + offset + Vector3.UP*0.057,0.0042,Model.COPPER)
		m.rod(p + Vector3.UP*0.04,Vector3(x,1.04,rear),0.009,Model.BRASS)

func _back(m: Model) -> void:
	m.box(Vector3(0,1.04,-0.455), Vector3(2.0,0.216,0.049),Model.TEAL,0.009)
	for j in 4:
		var p := Vector3(-1.0,1.022 + j * 0.033,-0.40)
		m.rod(p,p+Vector3.RIGHT*2,0.012,Model.COPPER if j % 2 == 1 else Model.IRON,Model.STEEL,16)
		for i in 9:
			m.hoop(p + Vector3.RIGHT * (0.135 + i * 0.213),Vector3.RIGHT,0.015,0.004,Model.BRASS)
	m.box(Vector3(0,1.159,-0.40),Vector3(2.02,0.042,0.135),Model.DARK,0.009)
	m.box(Vector3(0,1.141,-0.345),Vector3(1.98,0.008,0.009),Color("#ffba60"),0.002,Basis.IDENTITY,Model.LIGHT)
	for i in 7:
		var x := -0.78 + i * 0.26
		m.rod(Vector3(x,1.17,-0.45),Vector3(x+0.035,1.6,-0.45),0.022,Model.IRON)
	for i in 8:
		var x := -0.64 + i * 0.091 + (0.55 if i >= 4 else 0.0)
		var p := Vector3(x,1.18,-0.421)
		var h := 0.09 + (i*7 % 5)*0.023
		var pigment: Color = [Color("#b37020"), Color("#316e60"), Color("#62351e")][i%3]
		m.turn(p,PackedVector2Array([Vector2(0,0),Vector2(0.030,0.004),Vector2(0.032,h*0.66),
			Vector2(0.016,h*0.79),Vector2(0.014,h),Vector2(0.009,h)]),pigment,Model.GLASS,20)
		m.rod(p + Vector3.UP*(h*0.23),p + Vector3.UP*(h*0.49),0.0335,Model.CREAM,Model.FRAME,24)
		m.rod(p + Vector3.UP*h,p + Vector3.UP*(h+0.012),0.017,Model.BRASS)
	for i in 3:
		var at := Vector3(0.323 + i * 0.105,1.004,-0.295)
		m.turn(at,PackedVector2Array([Vector2(0,0),Vector2(0.038,0.003),Vector2(0.043,0.101),
			Vector2(0.041,0.107),Vector2(0.038,0.099),Vector2(0.034,0.012),Vector2(0,0.012)]),Model.BRASS,Model.STEEL,32)
		m.hoop(at + Vector3.UP*0.079,Vector3.UP,0.042,0.003,Model.COPPER)
	var soap := Vector3(0.161,1,-0.287)
	m.turn(soap,PackedVector2Array([Vector2(0,0),Vector2(0.039,0.005),Vector2(0.039,0.092),
		Vector2(0.021,0.108),Vector2(0.013,0.124)]),Model.TEAL,Model.GLASS,28)
	m.rod(soap+Vector3.UP*0.12,soap+Vector3.UP*0.148,0.014,Model.BRASS)
	m.rod(soap+Vector3.UP*0.144,soap+Vector3(0.043,0.144,0.023),0.006,Model.SINK)
	for height: float in [0.026,0.032,0.074]:
		m.hoop(soap+Vector3.UP*height,Vector3.UP,0.040,0.0018,Model.MINT)

func flow(time: float, amount: float, height: float) -> void:
	_water.set_shader_parameter("seconds",time)
	_stream.set_shader_parameter("seconds",time)
	var length := clampf(OUTLET.y-height,0.008,0.31)
	_jet.position = OUTLET + Vector3.DOWN * length * 0.5
	_jet.scale = Vector3(amount,length,amount)
