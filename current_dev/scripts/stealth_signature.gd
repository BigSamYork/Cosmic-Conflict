class_name StealthSignature
extends RefCounted

const CYCLE: float = 8.0
const CLOAK_START: float = 2.5
const CLOAK_END: float = 6.5
const REVEAL_DURATION: float = 3.0
const UNVEIL_TIME := 0.48
const SURFACE: Shader = preload("res://shaders/stealth_surface.gdshader")
var age: float = 0
var phase: float = 0
var revealed_remaining: float = 0
var meshes: Array[MeshInstance3D] = []
var originals: Array[Material] = []
var veils: Array[ShaderMaterial] = []
var was_cloaked := false
var discharge := 0.0

func attach(model: Node3D) -> void:
	for child: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var source: Material = child.material_override
		assert(source is StandardMaterial3D or source is ShaderMaterial)
		var material: ShaderMaterial
		if source is StandardMaterial3D or source == FleetArt.hull_material:
			material = ShaderMaterial.new()
			material.shader = SURFACE
			material.set_shader_parameter("hull_tint", source.albedo_color if source is StandardMaterial3D else Color.WHITE)
			material.set_shader_parameter("half_span", maxf(child.get_aabb().size.x * 0.5, 0.01))
		else:
			material = source.duplicate()
		meshes.append(child)
		originals.append(source)
		veils.append(material)
	refresh()

func active() -> bool:
	var cycle: float = fposmod(age + phase, CYCLE)
	return revealed_remaining <= 0 and cycle >= CLOAK_START and cycle < CLOAK_END

func advance(delta: float) -> void:
	age += delta
	revealed_remaining = maxf(0, revealed_remaining - delta)
	refresh(delta)

func reveal(duration: float = REVEAL_DURATION) -> void:
	revealed_remaining = maxf(revealed_remaining, duration)
	refresh()

func restore() -> void:
	discharge = 0.0
	was_cloaked = false
	for i in range(meshes.size()):
		if is_instance_valid(meshes[i]):
			meshes[i].material_override = originals[i]
			if originals[i] == FleetArt.hull_material:
				meshes[i].set_instance_shader_parameter(&"unveil", Vector2.ZERO)
			var scars := meshes[i].material_overlay as ShaderMaterial
			if scars != null:
				scars.set_shader_parameter("cloaked", false)

func refresh(delta: float = 0.0) -> void:
	var cloaked: bool = active()
	var reduced: bool = FleetArt.hull_material.get_shader_parameter("pulse_strength") == 0.0
	var previous := discharge
	# Only an actual transition starts the discharge. Sustained EMP and
	# damaged radar call reveal repeatedly while the ship is already visible.
	if age == 0.0 or cloaked or reduced:
		discharge = 0.0
	elif was_cloaked:
		discharge = 1.0
	else:
		discharge = maxf(0.0, discharge - delta / UNVEIL_TIME)
	was_cloaked = cloaked
	var collapsing := 0.0 if reduced else smoothstep(CLOAK_END - 0.55, CLOAK_END, fposmod(age + phase, CYCLE))
	for i in range(meshes.size()):
		if not is_instance_valid(meshes[i]):
			continue
		if previous > 0.0 and discharge == 0.0 and originals[i] == FleetArt.hull_material:
			meshes[i].set_instance_shader_parameter(&"unveil", Vector2.ZERO)
		meshes[i].material_override = veils[i] if cloaked else originals[i]
		if discharge > 0.0 and originals[i] == FleetArt.hull_material:
			var span: float = veils[i].get_shader_parameter("half_span")
			meshes[i].set_instance_shader_parameter(&"unveil", Vector2(discharge, span))
		var scars := meshes[i].material_overlay as ShaderMaterial
		if scars != null and scars.get_shader_parameter("cloaked") != cloaked:
			scars.set_shader_parameter("cloaked", cloaked)
		if not cloaked:
			continue
		if veils[i].shader == SURFACE:
			veils[i].set_shader_parameter("phase_time", phase if reduced else age + phase)
			veils[i].set_shader_parameter("collapse", collapsing)
		elif veils[i].shader == VectorArt.LINE_SHADER:
			veils[i].set_shader_parameter("effect_opacity", 0.36 if reduced else 0.36 + sin(age * 8 + phase) * 0.08)
			veils[i].set_shader_parameter("stroke_width", VectorArt.line_material.get_shader_parameter("stroke_width"))
			veils[i].set_shader_parameter("halo_strength", VectorArt.line_material.get_shader_parameter("halo_strength"))
