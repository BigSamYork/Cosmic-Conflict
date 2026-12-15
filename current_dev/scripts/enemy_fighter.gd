class_name EnemyFighter
extends RangeTarget

signal missile_requested(origin: Vector3, direction: Vector3)
signal web_requested
signal laser_requested(fighter: EnemyFighter)
const LASER_RANGE := 150.0
var laser_cooldown := 1.5
var web_layer: bool = false
var heavy: bool = false
var shielded_escort: bool = false
var cooldown: float = 2.0
var dogfight: bool = false
var sector_tactic := false
var skipped := false
var initial_armor := 0
var drive_clock := 0.0
var expired: bool = false
var age: float = 0.0
var spawn_frame: Transform3D
var approach_axis := Vector3.BACK
var spawn_position: Vector3
var velocity: Vector3
var lifetime: float = 23.0
var new_design: bool = false
var winged: bool = false
var delta_wing: bool = false
var sector: String = "ignis"
var cloak: StealthSignature
var insect_legs: Array[Node3D] = []
const SHIELD_CYCLE: float = 6.0
const SHIELD_OPEN_START: float = 3.4
const SHIELD_OPEN_END: float = 5.2
const STUN_DURATION: float = FlightState.EMP_STUN_DURATION
var motion_age: float = 0.0
var stun_remaining: float = 0.0
var shield_flash: float = 0.0
var shield_visual: Node3D
var shield_tier: int = -1
var shield_dome_material: ShaderMaterial
static var shield_material: StandardMaterial3D
const CURVED_SHIELD_SHADER := preload("res://shaders/enemy_shield.gdshader")

func _ready() -> void:
	super._ready()
	if sector != "ignis" or winged or delta_wing or new_design or (dogfight and heavy):
		for child in get_children():
			if child is CollisionShape3D:
				child.shape.size = Vector3(8.5, 5.0, 16.0) if dogfight and heavy else Vector3(8.5, 2.4, 7.0) if sector != "ignis" and not web_layer else Vector3(12.4, 4.0, 10.0) if winged else Vector3(9.2, 2, 11) if delta_wing else Vector3(8.3, 3.0, 7.0)
				if sector == "vespera" and not heavy and not web_layer:
					child.shape.size.z = 8.4
					child.position.z = -0.5
				elif sector == "xylo":
					child.shape.size = Vector3(10, 5, 16) if dogfight and heavy else Vector3(8.5, 3.2, 8)
				elif sector == "thalassa":
					child.shape.size = Vector3(14, 4, 10)
				elif sector == "kharon":
					child.shape.size = Vector3(9.5, 4, 9)
	if sector == "xylo" and not heavy:
		for side in [-1.0, 1.0]:
			for i in range(3):
				var leg: Node3D = XyloArt.insect_leg()
				leg.position = Vector3(side, 0, -0.7 + i * 0.8)
				leg.scale.x = side
				get_child(0).add_child(leg)
				insect_legs.append(leg)
	if sector == "vespera" and not heavy and not web_layer:
		cloak = StealthSignature.new()
		cloak.phase = phase
		cloak.attach(get_child(0))
	if heavy and sector != "xylo":
		var plating := FleetArt.model("heavy_armor")
		add_child(plating)
	elif not heavy and sector != "xylo" and int(roundf(absf(phase) * 10.0)) % 2 == 1:
		FleetArt.set_pristine(get_child(0), true)
	if has_directional_shield():
		refresh_shield_visual()
	reset()

func reset() -> void:
	super.reset()
	armor = ceili((10 if has_directional_shield() else 4 if web_layer else 5 if heavy else 2) * health_scale)
	if sector_tactic:
		armor = ceili((18 if heavy else 9 if web_layer else 6) * health_scale)
	laser_cooldown = 1.5
	initial_armor = armor
	skipped = false
	drive_clock = 0
	cooldown = 1.0 + fmod(phase, 2.0)
	expired = false
	age = 0.0
	motion_age = 0.0
	stun_remaining = 0.0
	shield_flash = 0.0
	if cloak != null:
		cloak.age = 0
		cloak.revealed_remaining = 0
		cloak.refresh()
	guided_lockable = cloak == null or not cloak.active()
	_update_shield()

func animate(time: float) -> void:
	for i in range(insect_legs.size()):
		var swing := sin(time * 4 + phase + i) * 0.18
		insect_legs[i].basis = Basis(Vector3.BACK, swing).scaled_local(Vector3(-1 if i < 3 else 1, 1, 1))
	if dogfight:
		return
	super.animate(time)

func _animate_rail(time: float) -> void:
	super._animate_rail(time)
	# The firing window follows the course even after the bow tracks a passing pilot.
	approach_axis = global_basis.z
	# Patrol around the assigned stretch of canyon rather than hovering at its marker.
	var turn := time * (0.72 if heavy else 1.1) + phase
	translate_object_local(Vector3(sin(turn) * (3.8 if heavy else 6.5), 1.8 + 1.6 * cos(turn), sin(turn * 0.73) * 16.0))
	if not heavy:
		if sector == "thalassa":
			position.y += sin(time * 0.6 + phase) * 2.0
			rotate_object_local(Vector3.FORWARD, sin(time * 0.6 + phase) * 0.16)
		elif sector == "kharon":
			position.x += sin(time * 0.8 + phase) * 1.2

func advance(delta: float, pilot: Vector3, velocity: Vector3) -> void:
	if destroyed or expired:
		return
	if cloak != null:
		cloak.advance(delta)
		guided_lockable = not cloak.active()
	var moving_delta: float = maxf(0.0, delta - stun_remaining)
	stun_remaining = maxf(0.0, stun_remaining - delta)
	shield_flash = maxf(0.0, shield_flash - delta)
	if dogfight:
		age += delta
		motion_age += moving_delta
		if age >= lifetime:
			expired = true
			collision_layer = 0
			hide()
			return
		var anchored := sector_tactic and sector == "kharon" and heavy and fposmod(motion_age + phase, 8.0) > 4.5
		var boosting := sector_tactic and sector == "ignis" and not heavy and fposmod(motion_age + phase, 6.0) > 4.3
		drive_clock += moving_delta * (0.08 if anchored else 2.8 if boosting else 1.0)
		global_position = spawn_position + self.velocity * drive_clock + spawn_frame.basis * Vector3(sin(motion_age * 0.9 + phase) * 5, sin(motion_age * 0.7 + phase) * 3, 0)
		if sector == "thalassa":
			global_position += spawn_frame.basis.y * sin(motion_age * 0.45 + phase) * 5
		elif sector == "kharon":
			global_position += spawn_frame.basis.x * sin(motion_age * 0.65 + phase) * 3
		var bow := global_position.direction_to(pilot) if anchored else self.velocity.normalized()
		if not bow.is_zero_approx():
			global_basis = Basis.looking_at(bow, Vector3.RIGHT if absf(bow.y) > 0.99 else Vector3.UP)
		if sector_tactic and not web_layer and not heavy:
			var pass_time := fposmod(motion_age + phase, 11.0)
			var sight := global_position.direction_to(pilot)
			if not sight.is_zero_approx():
				var track := smoothstep(4.0, 6.0, pass_time) * (1.0 - smoothstep(7.5, 9.0, pass_time))
				global_basis = global_basis.slerp(Basis.looking_at(sight, Vector3.RIGHT if absf(sight.y) > 0.99 else Vector3.UP), track)
		var bank: float = sin(motion_age * 0.8 + phase) * 0.28
		if has_directional_shield():
			var cycle: float = fposmod(age + phase, SHIELD_CYCLE)
			var opening: float = clampf((cycle - SHIELD_OPEN_START) / (SHIELD_OPEN_END - SHIELD_OPEN_START), 0.0, 1.0)
			bank += sin(opening * PI) * 0.7
		rotate_object_local(Vector3.FORWARD, bank)
	_update_shield()
	if stun_remaining > 0.0:
		return
	if sector_tactic and not web_layer:
		laser_cooldown = maxf(0, laser_cooldown - moving_delta)
		var gap := pilot - global_position
		if laser_cooldown == 0 and gap.length() < LASER_RANGE and (-global_basis.z).dot(gap.normalized()) > cos(deg_to_rad(3)):
			laser_requested.emit(self)
			laser_cooldown = 3.5
			if cloak != null:
				cloak.reveal(1.4)
				guided_lockable = true
	if (not dogfight and (pilot - global_position).dot(approach_axis) < 35.0) or global_position.distance_to(pilot) > (180.0 if dogfight else 330.0):
		return
	if dogfight and not web_layer and velocity.length_squared() > 0.1 and velocity.normalized().dot((global_position - pilot).normalized()) < -0.15:
		return
	cooldown -= moving_delta
	if cooldown <= 0.0:
		if web_layer:
			web_requested.emit()
			cooldown += 7.0
		else:
			var origin: Vector3 = global_position + (pilot - global_position).normalized() * 5
			if sector_tactic and sector == "thalassa" and not heavy:
				for side in [-1.0, 1.0]:
					var tip: Vector3 = origin + global_basis.x * side * 6.0
					missile_requested.emit(tip, EnemyMissile.aim_direction(tip, pilot + global_basis.x * side * 3, velocity))
			else:
				missile_requested.emit(origin, EnemyMissile.aim_direction(origin, pilot, velocity))
			if cloak != null:
				cloak.reveal(1.4)
				guided_lockable = true
			cooldown += (5.0 if heavy else 6.5) if dogfight else (3.2 if heavy else 4.5)

func has_directional_shield() -> bool:
	return dogfight and (heavy or shielded_escort)

func shield_active() -> bool:
	if not has_directional_shield() or destroyed or expired or stun_remaining > 0.0:
		return false
	if cloak != null and cloak.active():
		return false
	var cycle: float = fposmod(age + phase, SHIELD_CYCLE)
	return cycle < SHIELD_OPEN_START or cycle >= SHIELD_OPEN_END

func shield_blocks(shooter: Vector3) -> bool:
	if not shield_active():
		return false
	var toward_shooter: Vector3 = (shooter - global_position).normalized()
	return (-global_basis.z).dot(toward_shooter) >= 0.42

func flash_shield() -> void:
	shield_flash = 0.2
	_update_shield()

func stun() -> void:
	stun_remaining = STUN_DURATION
	if cloak != null:
		cloak.reveal()
		guided_lockable = true
	_update_shield()

func receive_hit(damage: int = 1) -> bool:
	var killed: bool = super.receive_hit(damage)
	if not killed and sector_tactic and sector == "vespera" and cloak != null and not skipped:
		skipped = true
		var skip := spawn_frame.basis.x * (18.0 if cos(phase) >= 0 else -18.0)
		spawn_position += skip
		global_position += skip
		cloak.reveal(1.4)
		guided_lockable = true
	if killed and cloak != null:
		cloak.restore()
	return killed

func _hull_shield_bounds() -> AABB:
	var hull_root := get_child(0) as Node3D
	if hull_root != null:
		for child in hull_root.find_children("*", "MeshInstance3D", true, false):
			var mi := child as MeshInstance3D
			if mi.mesh != null:
				var b := mi.mesh.get_aabb()
				var s := hull_root.scale.abs()
				return AABB(b.position * s, b.size * s)
	return AABB(Vector3(-4.2, -1.6, -8.0), Vector3(8.4, 4.4, 16.0))

func refresh_shield_visual() -> void:
	if not has_directional_shield():
		return
	var target_tier: int = VectorArt.graphics_quality
	if shield_visual != null and shield_tier == target_tier:
		_update_shield()
		return
	if shield_visual != null:
		remove_child(shield_visual)
		shield_visual.queue_free()
		shield_visual = null
	shield_dome_material = null
	shield_tier = target_tier
	var bounds := _hull_shield_bounds()
	if target_tier == 0:
		shield_visual = _create_flat_shield(bounds)
	else:
		shield_dome_material = ShaderMaterial.new()
		shield_dome_material.shader = CURVED_SHIELD_SHADER
		shield_visual = _create_curved_shield(bounds, target_tier, shield_dome_material)
	add_child(shield_visual)
	_update_shield()

func _update_shield() -> void:
	if shield_visual == null:
		return
	if shield_tier != VectorArt.graphics_quality:
		refresh_shield_visual()
		return
	shield_visual.visible = shield_active()
	var flash_ratio := clampf(shield_flash / 0.2, 0.0, 1.0)
	shield_visual.scale = Vector3.ONE * (1.0 + shield_flash * (0.45 if shield_tier == 0 else 0.14))
	if shield_dome_material != null:
		shield_dome_material.set_shader_parameter(&"hit_flash", flash_ratio)

static func _create_flat_shield(bounds: AABB) -> Node3D:
	var key := "gunship_flat_shield_w:%.1f:%.1f:%.1f" % [bounds.size.x, bounds.size.y, bounds.position.z]
	var cached: Node3D = VectorArt.cached_model(key)
	if cached != null:
		return cached
	var root := Node3D.new()
	var center := bounds.get_center()
	var rx := maxf(6.8, bounds.size.x * 0.88 + 1.8)
	var ry := maxf(4.6, bounds.size.y * 0.98 + 1.6)
	var front_z := bounds.position.z - 2.6
	var vertices := PackedVector3Array([Vector3(center.x, center.y, front_z - 0.85)])
	var triangles := PackedInt32Array()
	var rim := PackedVector3Array()
	const SEGMENTS: int = 16
	for i in range(SEGMENTS):
		var angle: float = i * TAU / SEGMENTS
		vertices.append(Vector3(center.x + cos(angle) * rx, center.y + sin(angle) * ry, front_z))
	for i in range(SEGMENTS):
		var a: int = i + 1
		var b: int = (i + 1) % SEGMENTS + 1
		triangles.append_array(PackedInt32Array([0, a, b]))
		rim.append_array(PackedVector3Array([vertices[a], vertices[b]]))
	var face: MeshInstance3D = VectorArt.solid(vertices, triangles, Color.WHITE)
	if shield_material == null:
		shield_material = StandardMaterial3D.new()
		shield_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		shield_material.cull_mode = BaseMaterial3D.CULL_DISABLED
		shield_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		shield_material.albedo_color = Color(0.15, 0.6, 1.0, 0.14)
	face.material_override = shield_material
	root.add_child(face)
	root.add_child(VectorArt.lines(rim, Color("#52bcff")))
	return VectorArt.remember_model(key, root)

static func _create_curved_shield(bounds: AABB, quality: int, dome_mat: ShaderMaterial) -> Node3D:
	# Wide-standoff ellipsoidal dome wrapping well clear of the hull from the bow apex
	# (u = +1.0, -Z) to u = +1/3 (-Z/3), covering exact 1/3 of the front of the ship.
	var center := bounds.get_center()
	var rx := maxf(7.2, bounds.size.x * 0.92 + 2.4)
	var ry := maxf(5.0, bounds.size.y * 1.05 + 2.2)
	var rz := maxf(9.6, bounds.size.z * 0.86 + 2.8)
	var rings: int = 24 if quality >= 2 else 14
	var sectors: int = 56 if quality >= 2 else 32
	var theta_max: float = acos(1.0 / 3.0) # Exact 1/3 front-of-ship axial & spherical zone wrap!

	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var stride := sectors + 1

	for r in range(rings + 1):
		var v_frac := float(r) / float(rings)
		var theta := theta_max * v_frac
		var st := sin(theta)
		var ct := cos(theta)
		for s in range(stride):
			var u_frac := float(s) / float(sectors)
			var phi := TAU * u_frac
			var unit_dir := Vector3(st * cos(phi), st * sin(phi), -ct)
			vertices.append(center + Vector3(unit_dir.x * rx, unit_dir.y * ry, unit_dir.z * rz))
			var grad := Vector3(unit_dir.x / (rx * rx), unit_dir.y / (ry * ry), unit_dir.z / (rz * rz)).normalized()
			normals.append(grad)
			uvs.append(Vector2(u_frac, v_frac))

	for r in range(rings):
		for s in range(sectors):
			var a := r * stride + s
			var b := a + 1
			var c := a + stride
			var d := c + 1
			indices.append_array(PackedInt32Array([a, b, d, a, d, c]))

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var dome := MeshInstance3D.new()
	dome.name = "CurvedShieldDome"
	dome.mesh = mesh
	dome.material_override = dome_mat
	dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	# Curved meridian ribs + 2/3 aft emitter boundary ring
	var wire := PackedVector3Array()
	for s in range(sectors):
		var a := rings * stride + s
		wire.append_array(PackedVector3Array([vertices[a], vertices[a + 1]]))
	var rib_count: int = 8 if quality >= 2 else 6
	for k in range(rib_count):
		var col := int(round(float(k) * sectors / rib_count))
		for r in range(rings):
			wire.append_array(PackedVector3Array([vertices[r * stride + col], vertices[(r + 1) * stride + col]]))
	var mid_ring := int(rings * 0.5)
	for s in range(sectors):
		var m := mid_ring * stride + s
		wire.append_array(PackedVector3Array([vertices[m], vertices[m + 1]]))

	var root := Node3D.new()
	root.add_child(dome)
	root.add_child(VectorArt.lines(wire, Color("#6fe0ff") if quality >= 2 else Color("#52bcff")))
	return root

static func _create_shield() -> Node3D:
	var default_bounds := AABB(Vector3(-4.2, -1.6, -8.0), Vector3(8.4, 4.4, 16.0))
	if VectorArt.graphics_quality == 0:
		return _create_flat_shield(default_bounds)
	var mat := ShaderMaterial.new()
	mat.shader = CURVED_SHIELD_SHADER
	return _create_curved_shield(default_bounds, VectorArt.graphics_quality, mat)

func create_model() -> Node3D:
	if FrontierArt.is_frontier(sector):
		return FrontierArt.fighter(sector, heavy)
	if sector == "xylo":
		var model: Node3D = XyloArt.hive_mother() if dogfight and heavy else XyloArt.insect()
		if dogfight and heavy:
			model.scale = Vector3.ONE * 2.5
		return model
	if web_layer:
		return EncounterArt.web_drone()
	if dogfight and heavy:
		return EncounterArt.escort_gunship()
	if sector == "cryo":
		return CryoArt.fighter()
	if sector == "vespera":
		return VesperaArt.fighter()
	if delta_wing:
		return EncounterArt.delta_fighter()
	if winged:
		return EncounterArt.strike_fighter()
	return EncounterArt.light_fighter() if new_design else super.create_model()
