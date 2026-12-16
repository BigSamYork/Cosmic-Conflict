class_name CabinHazards
extends Node2D

const CANOPY_SHADER := preload("res://shaders/canopy_damage.gdshader")
const SMOKE_FIRE_SHADER := preload("res://shaders/cabin_smoke_fire.gdshader")
const CANOPY_DETAIL := preload("res://assets/textures/canopy_damage_detail.png")
const SMOKE_FIRE_TEX := preload("res://assets/textures/cabin_smoke_fire.png")
# Coordinates on the 1376 x 768 artwork. The port seal is measured at
# x=157. Two more sites lie on the pressure bows or the upper window rims.
const PORT_SEAL_Y := {"rook": 602.0, "hawk": 588.0, "titan": 606.0, "bastion": 601.0, "emergency": 606.0}
const FRAME_SITES := {
	"rook": Vector4(146, 286, 1245, 346),
	"hawk": Vector4(92, 78, 1343, 140),
	"titan": Vector4(380, 286, 989, 346),
	"bastion": Vector4(105, 286, 1286, 346),
	"emergency": Vector4(92, 78, 1343, 140),
}

var canopy_layer := ColorRect.new()
var smoke_fire_layer := ColorRect.new()
var canopy_material := ShaderMaterial.new()
var smoke_fire_material := ShaderMaterial.new()
var cabin_age := 0.0
var current_damage := 0.0
var smoke_active := false
var fire_active := false
var fitted_frame: Texture2D
var fitted_ship := ""

func _ready() -> void:
	name = "CabinHazards"
	canopy_material.shader = CANOPY_SHADER
	canopy_material.set_shader_parameter(&"detail_tex", CANOPY_DETAIL)
	canopy_layer.name = "CanopyDamage"
	canopy_layer.size = CockpitInstruments.SOURCE_SIZE
	canopy_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canopy_layer.material = canopy_material
	add_child(canopy_layer)
	canopy_layer.hide()

	smoke_fire_material.shader = SMOKE_FIRE_SHADER
	smoke_fire_material.set_shader_parameter(&"smoke_fire_tex", SMOKE_FIRE_TEX)
	smoke_fire_layer.name = "CabinSmokeAndFire"
	smoke_fire_layer.size = CockpitInstruments.SOURCE_SIZE
	smoke_fire_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	smoke_fire_layer.material = smoke_fire_material
	add_child(smoke_fire_layer)
	smoke_fire_layer.hide()

func _fit_frame(ship: String) -> void:
	# The parent holds the exact composited frame including the active
	# weapons. A new fitting can change the mask without changing ships.
	var artwork := get_parent() as TextureRect
	if artwork == null or (artwork.texture == fitted_frame and ship == fitted_ship):
		return
	fitted_frame = artwork.texture
	fitted_ship = ship
	var seal := Vector2(157, float(PORT_SEAL_Y.get(ship, PORT_SEAL_Y.rook)))
	canopy_material.set_shader_parameter(&"frame_tex", fitted_frame)
	canopy_material.set_shader_parameter(&"frame_sites", FRAME_SITES.get(ship, FRAME_SITES.rook))
	canopy_material.set_shader_parameter(&"seal_origin", seal)
	smoke_fire_material.set_shader_parameter(&"frame_tex", fitted_frame)
	smoke_fire_material.set_shader_parameter(&"seal_origin", seal)

func reset() -> void:
	cabin_age = 0.0
	current_damage = 0.0
	smoke_active = false
	fire_active = false
	canopy_layer.hide()
	smoke_fire_layer.hide()

func update_state(delta: float, flight: FlightState, ship: String, active_cockpit: bool, paused: bool, reduced: bool) -> void:
	if not active_cockpit or flight == null or flight.training or flight.max_hull <= 0.0 or flight.hull <= 0.0:
		reset()
		return
	if not paused:
		cabin_age += delta
	current_damage = clampf(1.0 - flight.hull / flight.max_hull, 0.0, 1.0)
	var flash := clampf(flight.damage_flash / 0.35, 0.0, 1.0) * (0.25 if reduced else 1.0)
	canopy_layer.visible = current_damage > 0.005
	if canopy_layer.visible:
		_fit_frame(ship)
		canopy_material.set_shader_parameter(&"damage", current_damage)
		canopy_material.set_shader_parameter(&"hit_flash", flash)

	smoke_active = current_damage > 0.18
	fire_active = current_damage > 0.60
	smoke_fire_layer.visible = smoke_active
	if smoke_fire_layer.visible:
		var sway := Vector2.ZERO
		if flight.speed > 0.1:
			sway = Vector2(-flight.offset_velocity.x, flight.offset_velocity.y) / maxf(flight.speed, 10.0)
			sway = sway.limit_length(0.65)
		smoke_fire_material.set_shader_parameter(&"damage", current_damage)
		smoke_fire_material.set_shader_parameter(&"cabin_time", cabin_age)
		smoke_fire_material.set_shader_parameter(&"hit_flash", flash)
		smoke_fire_material.set_shader_parameter(&"sway", sway)
		smoke_fire_material.set_shader_parameter(&"reduced", reduced)
