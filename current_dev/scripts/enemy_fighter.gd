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
var pursuit: PursuitWing
var skipped := false
var initial_armor := 0
var drive_clock := 0.0
var expired: bool = false
var age: float = 0.0
var spawn_frame: Transform3D
var approach_axis := Vector3.BACK
var spawn_position: Vector3
var velocity: Vector3
# Mission wings must be destroyed. Only unnumbered support drones and
# scripted flybys can leave the battlefield when their flight path ends.
var encounter_id := -1
var attack_frame := Basis.IDENTITY
const TURN_RATE := 2.25
var dodge_left := Vector3.ZERO
var pursuing := false
var merchant := false
var assault_target: Node3D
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
var shield_glint: MeshInstance3D
var shield_bounds: AABB
var shield_contact := Vector3.INF
var shield_incoming := Vector3.BACK
const Discharge := preload("res://scripts/discharge_art.gd")
static var shield_material: StandardMaterial3D
const CURVED_SHIELD_SHADER := preload("res://shaders/enemy_shield.gdshader")

func _ready() -> void:
	if dogfight and not velocity.is_zero_approx():
		global_basis = Basis.looking_at(velocity.normalized(), spawn_frame.basis.y)
	super._ready()
	if merchant:
		var bounds := _hull_shield_bounds()
		for child in get_children():
			if child is CollisionShape3D:
				child.shape.size = bounds.size
				child.position = bounds.get_center()
		reset()
		return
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
		add_child(FleetArt.heavy_armor(get_child(0)))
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
	if merchant:
		armor = ceili(14 * health_scale)
	laser_cooldown = 1.5
	initial_armor = armor
	skipped = false
	drive_clock = 0
	cooldown = 1.0 + fmod(phase, 2.0)
	expired = false
	pursuing = false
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
		if merchant:
			_flee(moving_delta, pilot)
			return
		if encounter_id < 0 and age >= lifetime:
			expired = true
			collision_layer = 0
			hide()
			return
		var anchored := sector_tactic and sector == "kharon" and heavy and fposmod(motion_age + phase, 8.0) > 4.5
		var boosting := sector_tactic and sector == "ignis" and not heavy and fposmod(motion_age + phase, 6.0) > 4.3
		var intercept_at := pursuit.intercept_at if pursuit != null else 5.6
		if encounter_id >= 0 and sector_tactic and motion_age > intercept_at:
			pursuing = true
		if pursuing:
			_intercept(moving_delta, pilot, anchored, boosting)
		else:
			drive_clock += moving_delta * (0.08 if anchored else 2.8 if boosting else 1.0)
			var weave := Vector3(sin(motion_age * 0.9 + phase) * 5, sin(motion_age * 0.7 + phase) * 3, 0)
			if sector == "thalassa":
				weave.y += sin(motion_age * 0.45 + phase) * 5
			elif sector == "kharon":
				weave.x += sin(motion_age * 0.65 + phase) * 3
			# Spawn and breakaway both start at the last visible formation pose.
			global_position = spawn_position + self.velocity * drive_clock + spawn_frame.basis * weave * smoothstep(0.0, 1.0, motion_age)
		if not dodge_left.is_zero_approx():
			var step := dodge_left.limit_length(36.0 * moving_delta)
			dodge_left -= step
			spawn_position += step
			global_position += step
		var bombing := assault_target != null and assault_target.visible
		var aim := assault_target.global_position if bombing else pilot
		var bow := global_position.direction_to(aim) if anchored or bombing else self.velocity.normalized()
		var attitude := global_basis
		if not bow.is_zero_approx():
			attitude = Basis.looking_at(bow, Vector3.RIGHT if absf(bow.y) > 0.99 else Vector3.UP)
		if sector_tactic and not web_layer and not anchored and not bombing:
			var pass_time := fposmod(motion_age + phase, 8.5)
			var sight := global_position.direction_to(pilot)
			if not sight.is_zero_approx():
				var track := smoothstep(2.5, 3.7, pass_time) * (1.0 - smoothstep(5.2, 6.7, pass_time))
				if pursuit != null:
					# Shorter breaks between attack runs. The bow still has to
					# come round, exposing the side of the directional shield.
					track = smoothstep(0.5, 1.6, pass_time) * (1.0 - smoothstep(5.9, 7.4, pass_time))
				attitude = attitude.slerp(Basis.looking_at(sight, Vector3.RIGHT if absf(sight.y) > 0.99 else Vector3.UP), track)
		var bank: float = sin(motion_age * 0.8 + phase) * 0.28
		if has_directional_shield():
			var cycle: float = fposmod(age + phase, SHIELD_CYCLE)
			var opening: float = clampf((cycle - SHIELD_OPEN_START) / (SHIELD_OPEN_END - SHIELD_OPEN_START), 0.0, 1.0)
			bank += sin(opening * PI) * 0.7
		_steer(attitude * Basis(Vector3.FORWARD, bank), moving_delta)
	_update_shield()
	if stun_remaining > 0.0:
		return
	if sector_tactic and not web_layer:
		laser_cooldown = maxf(0, laser_cooldown - moving_delta)
		var gap := (assault_target.global_position if assault_target != null else pilot) - global_position
		if laser_cooldown == 0 and gap.length() < LASER_RANGE and (-global_basis.z).dot(gap.normalized()) > cos(deg_to_rad(3)):
			laser_requested.emit(self)
			laser_cooldown = pursuit.laser_interval if pursuit != null else 3.0
			if cloak != null:
				cloak.reveal(1.4)
				guided_lockable = true
	if assault_target != null:
		return # Guns committed to the station tender.
	if (not dogfight and (pilot - global_position).dot(approach_axis) < 35.0) or global_position.distance_to(pilot) > (180.0 if dogfight else 330.0):
		return
	if dogfight and not web_layer:
		# A launcher reloads during the flanking pass, but waits for a clear
		# approach before firing. It cannot store a burst of missed shots.
		cooldown = maxf(0.0, cooldown - moving_delta)
		if global_position.distance_to(pilot) < 26.0:
			return # Break away rather than launching point-blank.
		if velocity.length_squared() > 0.1 and velocity.normalized().dot((global_position - pilot).normalized()) < -0.15:
			return
	else:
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
			var reload_time := (4.4 if heavy else 5.6) if dogfight else (3.2 if heavy else 4.5)
			cooldown += reload_time * (pursuit.missile_reload if pursuit != null else 1.0)

func _steer(attitude: Basis, delta: float) -> void:
	var from := global_basis.get_rotation_quaternion()
	var to := attitude.get_rotation_quaternion()
	var angle := from.angle_to(to)
	var rate := TURN_RATE * (0.76 if heavy else 1.0)
	global_basis = Basis(from.slerp(to, minf(1.0, rate * delta / maxf(0.0001, angle))))

func _flee(delta: float, pilot: Vector3) -> void:
	if delta <= 0:
		return
	# An unarmed freighter runs ahead of the pursuer, jinking harder when
	# hit. At the edge of the engagement it banks back for another pass.
	var offset := global_position - pilot
	var heading := -spawn_frame.basis.z
	var evade := 9.0 if armor == initial_armor else 17.0
	var desired := heading * (29.0 + 5.0 * sin(motion_age * 0.7))
	desired += spawn_frame.basis * Vector3(cos(motion_age * 1.1) * evade, sin(motion_age * 1.5) * evade * 0.44, 0)
	if offset.length() > 155.0 or offset.dot(heading) < 36.0:
		pursuing = true
	if pursuing:
		var lane := attack_frame * Vector3(22 * cos(motion_age), 5, -104)
		desired = (lane - offset).limit_length(60.0)
		if offset.distance_to(lane) < 45.0:
			spawn_frame.basis = attack_frame
			pursuing = false
	velocity = velocity.move_toward(desired, delta * 38.0)
	global_position += velocity * delta
	var bow := velocity.normalized()
	if not bow.is_zero_approx():
		var attitude := Basis.looking_at(bow, Vector3.RIGHT if absf(bow.y) > 0.99 else Vector3.UP)
		_steer(attitude.rotated(bow, sin(motion_age * 1.1) * 0.31), delta)

func _intercept(delta: float, pilot: Vector3, anchored: bool, boosting: bool) -> void:
	# Chase a moving firing lane rather than copying the pilot's transform.
	# The closing speed can outrun full throttle even after a missed pass.
	if delta <= 0:
		return
	var pass_angle := motion_age * 0.49 + phase
	var side := -1.0 if encounter_id % 2 else 1.0
	var flank := side * (11.0 if heavy else 28.0)
	var run := 75.0 + 24.0 * cos(pass_angle)
	var lane := Vector3(flank + sin(pass_angle * 1.4) * 19, sin(pass_angle * 1.8) * 9.0, -run)
	if pursuit != null and pursuit.is_fleet():
		# Split high and low while the gunship covers the centre line.
		if encounter_id % 3 != 2:
			lane.y += 18.0 * side
		lane.z += 13.0 if heavy else -12.0
	# Pass on the near side of the pilot before cutting across the nose.
	# Charging directly through the player's blind spot causes unavoidable
	# contact damage, particularly at full throttle in the starter hull.
	var local := attack_frame.inverse() * (global_position - pilot)
	var pass_side := signf(local.x) if absf(local.x) > 1.0 else side
	lane.x = lerpf(lane.x, pass_side * 30.0, smoothstep(-38.0, -8.0, local.z))
	var gap := pilot + attack_frame * lane - global_position
	var thrust := 1.22 if pursuit != null else 1.0
	var approach := (gap * 1.25).limit_length((90.0 if boosting else 74.0) * thrust)
	if anchored and global_position.distance_to(pilot) < 150:
		approach *= 0.08
	velocity = velocity.move_toward(approach, delta * (44.0 if heavy else 68.0) * thrust)
	global_position += velocity * delta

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

func flash_shield(at := Vector3.INF, incoming := Vector3.BACK) -> void:
	shield_flash = 0.2
	shield_contact = to_local(at) if at.is_finite() else Vector3.INF
	shield_incoming = (global_basis.inverse() * incoming).normalized()
	_place_shield_flash()
	_update_shield()

func _place_shield_flash() -> void:
	if shield_visual == null:
		return
	var center := shield_bounds.get_center()
	var axes := _shield_axes(shield_bounds, shield_tier)
	var reverse := -shield_incoming if shield_incoming.z > 0.001 else Vector3.FORWARD
	var point := shield_contact if shield_contact.is_finite() else center
	if shield_tier == 0:
		# Follow the shallow dish, including its setback from the bow.
		var z := shield_bounds.position.z - 2.6
		var uv := Vector2.ZERO
		for _step in 2:
			var along := (z - 0.85 * (1.0 - uv.length_squared()) - point.z) / reverse.z
			var offset := (point + reverse * along - center) / axes
			uv = Vector2(offset.x, offset.y).limit_length(0.965)
		shield_glint.position = Vector3(center.x + axes.x * uv.x, center.y + axes.y * uv.y,
			z - 0.85 * (1.0 - uv.length_squared()))
		return
	# Trace backwards from the blocked target in unit ellipsoid space.
	# A very oblique graze is clamped to the open edge of the forward cap.
	var local := (point - center) / axes
	var ray := (reverse / axes).normalized()
	var projection := -local.dot(ray)
	var root := maxf(0.0, projection * projection + 1.0 - local.length_squared())
	var surface := local + ray * (projection + sqrt(root))
	var xy := Vector2(surface.x, surface.y).limit_length(sqrt(8.0 / 9.0))
	var contact := center + axes * Vector3(xy.x, xy.y, -sqrt(1.0 - xy.length_squared()))
	shield_dome_material.set_shader_parameter(&"hit_position", contact)
	shield_glint.position = contact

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
		dodge_left = spawn_frame.basis.x * (18.0 if cos(phase) >= 0 else -18.0)
		cloak.reveal(1.4)
		guided_lockable = true
	if killed and cloak != null:
		cloak.restore()
	return killed

func laser_port() -> Vector3:
	# The gameplay ray begins six metres out. Trace the art back to the
	# actual central fairing once per mesh, clear of protruding wing tips.
	var hull := get_child(0) as Node3D
	var face := hull.get_child(0) as MeshInstance3D
	if face == null or face.mesh == null:
		return to_global(Vector3.FORWARD * -_hull_shield_bounds().position.z)
	var mesh := face.mesh
	# The hive mother faces +Z in the cinematic rig. Its forward contact
	# in flight is at the opposite end of the mesh from a regular ship's.
	var reversed := hull.basis.z.z < 0.0
	var key := &"laser_port_reverse" if reversed else &"laser_port"
	if not mesh.has_meta(key):
		var bounds := mesh.get_aabb()
		var a := Vector3(0, 0, bounds.position.z - 0.5)
		var b := Vector3(0, 0, bounds.end.z + 0.5)
		var hit := mesh.generate_triangle_mesh().intersect_segment(b if reversed else a, a if reversed else b)
		mesh.set_meta(key, hit.get("position", Vector3(0, 0, bounds.end.z if reversed else bounds.position.z)))
	return face.to_global(mesh.get_meta(key))

func _hull_shield_bounds() -> AABB:
	var hull_root := get_child(0) as Node3D
	if hull_root != null:
		for child in hull_root.find_children("*", "MeshInstance3D", true, false):
			var mi := child as MeshInstance3D
			if mi.mesh != null:
				return hull_root.transform * mi.transform * mi.mesh.get_aabb()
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
	shield_glint = null
	shield_tier = target_tier
	shield_bounds = _hull_shield_bounds()
	if target_tier == 0:
		shield_visual = _create_flat_shield(shield_bounds)
	else:
		shield_dome_material = ShaderMaterial.new()
		shield_dome_material.shader = CURVED_SHIELD_SHADER
		shield_visual = _create_curved_shield(shield_bounds, target_tier, shield_dome_material)
	shield_glint = Discharge.glow(Color("#62cdff"), 2.5 if target_tier == 0 else 1.9)
	shield_visual.add_child(shield_glint)
	add_child(shield_visual)
	_place_shield_flash()
	_update_shield()

func _update_shield() -> void:
	if shield_visual == null:
		return
	if shield_tier != VectorArt.graphics_quality:
		refresh_shield_visual()
		return
	shield_visual.visible = shield_active()
	var flash_ratio := clampf(shield_flash / 0.2, 0.0, 1.0)
	if shield_glint != null:
		shield_glint.visible = flash_ratio > 0.0
		if shield_glint.visible:
			shield_glint.scale = Vector3.ONE * (1.0 + 1.9 * (1.0 - flash_ratio))
			Discharge.drive(shield_glint, 1.0 - flash_ratio, flash_ratio * 0.84)
	if shield_dome_material != null:
		shield_dome_material.set_shader_parameter(&"hit_flash", flash_ratio)

static func _shield_axes(bounds: AABB, quality: int) -> Vector3:
	if quality == 0:
		return Vector3(maxf(6.8, bounds.size.x * 0.88 + 1.8), maxf(4.6, bounds.size.y * 0.98 + 1.6), 1.0)
	return Vector3(maxf(7.2, bounds.size.x * 0.92 + 2.4), maxf(5.0, bounds.size.y * 1.05 + 2.2),
		maxf(9.6, bounds.size.z * 0.86 + 2.8))

static func _create_flat_shield(bounds: AABB) -> Node3D:
	var key := "shield_plate:" + str(bounds)
	var cached := VectorArt.cached_model(key)
	if cached != null:
		return cached
	var root := Node3D.new()
	var center := bounds.get_center()
	var axes := _shield_axes(bounds, 0)
	var front_z := bounds.position.z - 2.6
	var vertices := PackedVector3Array([Vector3(center.x, center.y, front_z - 0.85)])
	var colors := PackedColorArray([Color(1, 1, 1, 0.036)])
	var triangles := PackedInt32Array()
	const SEGMENTS := 36
	const RINGS := [Vector2(0.69, 0.050), Vector2(0.88, 0.103), Vector2(0.95, 0.34), Vector2(1.0, 0.0)]
	for ring in RINGS.size():
		var radius: float = RINGS[ring].x
		for i in SEGMENTS:
			var angle := i * TAU / SEGMENTS
			vertices.append(Vector3(center.x + cos(angle) * axes.x * radius,
				center.y + sin(angle) * axes.y * radius, front_z - 0.85 * (1.0 - radius * radius)))
			colors.append(Color(1, 1, 1, RINGS[ring].y))
			var a := 1 + ring * SEGMENTS + i
			var b := 1 + ring * SEGMENTS + (i + 1) % SEGMENTS
			if ring == 0:
				triangles.append_array(PackedInt32Array([0, a, b]))
			else:
				triangles.append_array(PackedInt32Array([a - SEGMENTS, a, b, a - SEGMENTS, b, b - SEGMENTS]))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = triangles
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var face := MeshInstance3D.new()
	face.mesh = mesh
	face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if shield_material == null:
		shield_material = StandardMaterial3D.new()
		shield_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		shield_material.cull_mode = BaseMaterial3D.CULL_DISABLED
		shield_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		shield_material.vertex_color_use_as_albedo = true
		shield_material.albedo_color = Color("#47b3fb")
	face.material_override = shield_material
	root.add_child(face)
	return VectorArt.remember_model(key, root)

static func _create_curved_shield(bounds: AABB, quality: int, dome_mat: ShaderMaterial) -> Node3D:
	# Wide-standoff ellipsoidal dome wrapping well clear of the hull from the bow apex
	# (u = +1.0, -Z) to u = +1/3 (-Z/3), covering exact 1/3 of the front of the ship.
	var center := bounds.get_center()
	var axes := _shield_axes(bounds, quality)
	var rings: int = 24 if quality >= 2 else 14
	var sectors: int = 56 if quality >= 2 else 32
	var theta_max: float = acos(1.0 / 3.0)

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
			vertices.append(center + unit_dir * axes)
			# The gradient uses the already scaled vertex divided by axes².
			normals.append((unit_dir / axes).normalized())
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

	var root := Node3D.new()
	root.add_child(dome)
	return root

static func _create_shield() -> Node3D:
	var default_bounds := AABB(Vector3(-4.2, -1.6, -8.0), Vector3(8.4, 4.4, 16.0))
	if VectorArt.graphics_quality == 0:
		return _create_flat_shield(default_bounds)
	var mat := ShaderMaterial.new()
	mat.shader = CURVED_SHIELD_SHADER
	return _create_curved_shield(default_bounds, VectorArt.graphics_quality, mat)

func create_model() -> Node3D:
	if merchant:
		return FleetArt.model("traffic")
	if FrontierArt.is_frontier(sector):
		return FrontierArt.fighter(sector, heavy)
	if sector == "xylo":
		var model: Node3D = XyloArt.hive_mother() if dogfight and heavy else XyloArt.insect()
		if dogfight and heavy:
			# Match the skirmisher's head-first pose without reversing flight.
			model.rotate_y(PI)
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
