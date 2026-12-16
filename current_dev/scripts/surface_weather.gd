class_name SurfaceWeather
extends MultiMeshInstance3D

const SKY_FX := preload("res://shaders/surface_weather.gdshader")
# Aerosol color, width in metres, fall speed, crosswind, aspect and count.
# The last two columns cap High and Medium independently in the same draw.
enum Kind { ASH, SNOW, RAIN, POLLEN, SQUALL, SAND }
const CLIMATES := {
	"ignis": [Color("#d4c3a8"), 0.075, -2.1, 2.34, 1.2, Kind.ASH, 364, 164],
	"cryo": [Color("#d9edf9"), 0.104, 2.3, 2.8, 1.1, Kind.SNOW, 660, 356],
	"vespera": [Color("#a9bad5"), 0.043, 12.1, 3.45, 9.3, Kind.RAIN, 840, 436],
	"xylo": [Color("#f3cf85"), 0.089, -0.58, 0.78, 1.2, Kind.POLLEN, 266, 148],
	"thalassa": [Color("#bbd8df"), 0.049, 10.4, 7.8, 8.1, Kind.SQUALL, 872, 424],
	"kharon": [Color("#c0a985"), 0.049, 1.9, 9.6, 1.86, Kind.SAND, 540, 284]
}
var weather_material := ShaderMaterial.new()
var age := 0.0
var climate := ""
var active := false
var sky_material: ShaderMaterial
var sky_frame := -1

func _ready() -> void:
	var environment := get_world_3d().environment
	if environment != null and environment.sky != null and environment.sky.sky_material is ShaderMaterial:
		sky_material = environment.sky.sky_material
		sky_material.set_shader_parameter("cloud_atlas", preload("res://assets/ground/sector_sky.png"))
	var flake := QuadMesh.new()
	flake.size = Vector2.ONE
	var field := MultiMesh.new()
	field.transform_format = MultiMesh.TRANSFORM_3D
	field.use_colors = true
	field.use_custom_data = true
	field.mesh = flake
	var capacity := 0
	for values: Array in CLIMATES.values():
		capacity = maxi(capacity, values[6])
	field.instance_count = capacity
	field.visible_instance_count = 0
	field.custom_aabb = AABB(Vector3(-68, -68, -72), Vector3(136, 136, 72))
	var random := RandomNumberGenerator.new()
	random.seed = 473991
	for i in field.instance_count:
		field.set_instance_transform(i, Transform3D.IDENTITY)
		field.set_instance_color(i, Color.WHITE)
		field.set_instance_custom_data(i, Color(random.randf(), random.randf(), random.randf(), random.randf()))
	multimesh = field
	weather_material.shader = SKY_FX
	material_override = weather_material
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visible = active
	if not climate.is_empty():
		_set_parameters()
		_update_count()

func configure(sector: String, ground: bool, reduced: bool) -> void:
	active = ground and not reduced
	visible = active
	if sector != climate:
		climate = sector
		age = 0.0
		sky_frame = -1
		if is_node_ready():
			_set_parameters()
	if multimesh != null:
		_update_count()

func _update_count() -> void:
	var values: Array = CLIMATES.get(climate, CLIMATES["ignis"])
	var count: int = values[6] if VectorArt.graphics_quality >= 2 else values[7]
	multimesh.visible_instance_count = count if active else 0

func _set_parameters() -> void:
	var values: Array = CLIMATES.get(climate, CLIMATES["ignis"])
	weather_material.set_shader_parameter("kind", values[5])
	weather_material.set_shader_parameter("tint", values[0])
	weather_material.set_shader_parameter("conditions", Vector4(values[1], values[2], values[3], values[4]))
	weather_material.set_shader_parameter("flight_time", age)

func advance(delta: float) -> void:
	if not active or not is_inside_tree():
		return
	age += delta
	weather_material.set_shader_parameter("flight_time", age)
	# Cloud drift moves less than a texel per update. Avoid regenerating the
	# sky's radiance map at the particle simulation rate.
	var frame := floori(age * 4.0)
	if sky_material != null and frame != sky_frame:
		sky_frame = frame
		sky_material.set_shader_parameter("surface_time", age)
