extends SceneTree

var failures := 0
const PILOT := Vector3(0, 9, 110)

func _initialize() -> void:
	call_deferred("run")

func check(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		failures += 1

func hit(part: BossPart) -> void:
	check(part.unlocked, "Route requires an accessible subsystem")
	part.receive_hit(part.maximum_armor)

func run() -> void:
	for sector in SectorCatalog.AVAILABLE:
		for orbital in [false, true]:
			verify_contract(sector, orbital)
			verify_breach_mounts(sector, orbital)
			await verify_aim_points(sector, orbital)
		await verify_tower(sector)
		verify_pursuit_contact(sector)
		verify_wreck_seams(sector)
		if sector in BossEncounter.BossFooting.RUNNING_GEAR:
			verify_suspension(sector)
		elif sector == "xylo":
			verify_stride(sector)
	verify_thalassa_ship_and_kharon_walker()
	verify_turret()
	await process_frame
	print("SIEGE_TACTICS_FAILURES=", failures)
	quit(failures)

func verify_pursuit_contact(sector: String) -> void:
	const Footing := BossEncounter.BossFooting
	var course := Transform3D(Basis.from_euler(Vector3(0.18, 0.53, -0.3)), Vector3(-2630, 615, -9440))
	var boss := BossEncounter.new()
	boss.sector = sector
	root.add_child(boss)
	boss.configure_pursuit(Transform3D.IDENTITY, 3780, course)
	var hull: Vector4 = Footing.UNDERSIDE[sector]
	for step in 30:
		boss.age = step * 1.963
		boss.ocean_age = boss.age
		boss.attack_brace = sin(boss.age * 0.75)
		boss._update_pursuit()
		var pose := course.affine_inverse() * boss.global_transform
		var belly := pose * Vector3(0, -hull.w, hull.z)
		var axis := Vector2(pose.basis.z.x, pose.basis.z.z).normalized()
		var contact := Footing.shadow_pose
		check(Footing.shadow_owner == boss.get_instance_id(), "Active pursuit owns the terrain projection")
		check(Vector2(contact.x, contact.y).distance_to(Vector2(belly.x, belly.z)) < 0.003, "Projection follows bank and course")
		check(Vector2(contact.z, contact.w).dot(axis) > 0.9999, "Shadow turns with the chassis")
		var floor_y := FrontierArt.sea_frame(belly, boss.ocean_age).origin.y if sector == "thalassa" else GroundArt.surface_height(
				belly, GroundArt.surface_plane(belly, sector, false))
		var spread := smoothstep(0.0, 7.0, belly.y - floor_y)
		check(is_equal_approx(Footing.shadow_shape.z, 0.8 - 0.38 * spread), "Hull opacity reflects clearance")
		check(is_equal_approx(Footing.shadow_shape.w, spread), "The penumbra softens with height")
	boss.begin_destruction()
	boss.advance(1.0, PILOT, Vector3.ZERO)
	boss.advance(0.6, PILOT, Vector3.ZERO)
	check(Footing.shadow_owner == 0 and Footing.shadow_shape == Vector4.ZERO, "Sunk wreck leaves no projection")
	boss.free()
	var replacement := BossEncounter.new()
	replacement.sector = sector
	root.add_child(replacement)
	replacement.configure_pursuit(Transform3D.IDENTITY)
	var orbit := BossEncounter.new()
	orbit.orbital = true
	orbit.sector = sector
	root.add_child(orbit)
	orbit.configure_pursuit(Transform3D.IDENTITY)
	check(Footing.shadow_owner == 0 and Footing.shadow_shape == Vector4.ZERO, "Entering orbit clears the earlier ground shadow")
	replacement.free()
	orbit.free()

func verify_suspension(sector: String) -> void:
	var boss := BossEncounter.new()
	boss.sector = sector
	root.add_child(boss)
	var ends: Vector3 = BossEncounter.BossFooting.RUNNING_GEAR[sector]
	var initial_tier := VectorArt.graphics_quality
	var course := Transform3D(Basis.from_euler(Vector3(0.2, 0.7, -0.35)), Vector3(84, -12, 310))
	boss.configure_pursuit(Transform3D.IDENTITY, 4060, course)
	boss.aggression = 2.0
	for tier in 3:
		VectorArt.set_graphics_quality(tier)
		for step in 24:
			boss.age = step * 4.913
			boss.attack_brace = sin(boss.age * 1.41)
			boss._update_pursuit()
			for side in 2:
				var gear := boss.model.get_child(side + 1) as MeshInstance3D
				var shoe := boss.body.get_child(side + 1) as CollisionShape3D
				var follows := gear.global_transform.is_equal_approx(shoe.global_transform)
				check(follows and shoe.shape == gear.mesh.get_meta(&"pilot_hull"), "Collision follows the running gear")
				var frame := course.affine_inverse() * gear.global_transform
				check(frame.basis.get_scale().is_equal_approx(Vector3.ONE), "Banking preserves wheel and shoe shape")
				for z: float in [ends.y, ends.z]:
					var sole := frame * Vector3(-ends.x if side == 0 else ends.x, -10.62, z)
					var face := GroundArt.surface_plane(sole, sector, false)
					var depth := GroundArt.surface_height(sole, face) - sole.y
					check(depth > 0.0 and depth < 0.14, "Front and back bear lightly on the rendered road")
	VectorArt.set_graphics_quality(initial_tier)
	boss.free()

func verify_stride(sector: String) -> void:
	const Footing := BossEncounter.BossFooting
	var boss := BossEncounter.new()
	boss.sector = sector
	root.add_child(boss)
	var marine := sector == "thalassa"
	var limbs := boss.tempest_legs if marine else boss.bio_legs
	var knee := Footing.MARINE_KNEE if marine else Footing.TITAN_KNEE
	var sole := Footing.MARINE_SOLE if marine else Footing.TITAN_SOLE
	var ankle := sole + Vector3.UP * (Footing.MARINE_HEIGHT if marine else Footing.TITAN_HEIGHT)
	var states := Vector2i.ZERO
	var course := Transform3D(Basis.from_euler(Vector3(-0.24, -0.42, 0.31)), Vector3(-314, 29, 14))
	boss.configure_pursuit(Transform3D.IDENTITY, 3500, course)
	for step in 90:
		boss.age = 29.45 + step / 60.0
		boss.ocean_age = boss.age
		boss.aggression = 2.0
		boss.attack_brace = sin(boss.age * 2.7)
		boss.parts[0].destroyed = marine and step > 44
		boss._update_pursuit()
		for leg: Node3D in limbs:
			var thigh := leg.get_child(0) as MeshInstance3D
			var shin := leg.get_child(1) as MeshInstance3D
			var shoe := leg.get_child(2) as MeshInstance3D
			check((thigh.transform * knee).distance_to(shin.transform * knee) < 0.001, "Knee remains seated")
			check((shoe.transform * ankle).distance_to(shin.transform * ankle) < 0.001, "Ankle remains seated")
			var point := course.affine_inverse() * (shoe.global_transform * sole)
			var anchor: Vector3 = leg.get_meta(&"foot_plant")
			var surface := FrontierArt.sea_frame(anchor, boss.ocean_age) if marine else Transform3D(
					Basis.IDENTITY, Vector3(anchor.x, -1.0, anchor.z))
			var planted := surface.origin - surface.basis.y * (0.385 if marine else 0.095)
			if point.distance_to(planted) < 0.005:
				states.x += 1
			elif point.y > planted.y + 0.8:
				states.y += 1
	check(states.x >= 40 and states.y >= 24, "Both stance and recovery occur during the short approach")
	boss.free()

func verify_aim_points(sector: String, orbital: bool) -> void:
	var boss := BossEncounter.new()
	boss.sector = sector
	boss.orbital = orbital
	root.add_child(boss)
	await physics_frame
	await physics_frame
	var origin := Vector3(0, 0, 112.5 if orbital else 82.5)
	if sector == "xylo":
		var protected_armor := boss.core.armor
		boss.core.receive_hit(20)
		check(boss.core.armor == protected_armor and boss.core.shield_cover.is_visible_in_tree(), "The closed chest guards the heart")
		if orbital:
			for spitter in boss.turrets.slice(0, 3):
				hit(spitter)
		else:
			hit(boss.parts[0])
			hit(boss.parts[1])
		boss.advance(0.01, origin, Vector3.ZERO)
		await physics_frame
		await physics_frame
	for part in boss.parts:
		if part.destroyed:
			continue
		var aim := part.aim_point()
		var ray := PhysicsRayQueryParameters3D.create(origin, aim + origin.direction_to(aim) * 6, 3)
		var hit := boss.get_world_3d().direct_space_state.intersect_ray(ray)
		check(hit.get("collider") == part, "%s %s: pilot can aim at %s" % [sector, "orbit" if orbital else "ground", boss.part_label(part)])
	if sector == "xylo":
		check(boss.core.face_offset.is_zero_approx() and boss.core.position.x > 0 and boss.core.target_face.get_child(0).name == "boss_heart", "Xylo heart is set into the left side of the body")
		check(boss.core.unlocked and not boss.core.shield_cover.is_visible_in_tree(), "Breaking the interlock opens the chest")
		for rib_height: float in [0.29, -0.45]:
			var rib := boss.core.to_global(Vector3.UP * rib_height * boss.core.nacelle_radius)
			var ray := PhysicsRayQueryParameters3D.create(rib + Vector3.BACK * 80, rib + Vector3.FORWARD * 5, 3)
			var blocked := boss.get_world_3d().direct_space_state.intersect_ray(ray)
			check(blocked.get("collider") == boss.body, "Intact ribs still stop shots over the exposed heart")
	if sector in ["xylo", "cryo", "vespera"]:
		verify_animated_core(boss.core, sector)
	boss.free()

func verify_animated_core(core: BossPart, sector: String) -> void:
	var track: StringName = {"xylo": &"Systole", "cryo": &"Vent", "vespera": &"Refract"}[sector]
	var surface := core.face_mesh
	check(surface.get_blend_shape_count() == 1, "Imported %s core carries its moving geometry" % sector)
	if surface.get_blend_shape_count() != 1:
		return
	check(surface.mesh.get_blend_shape_name(0) == track, "Correct %s animation is bound" % track)
	core.unlocked = true
	core.animate_reactor(0.192)
	var peak := surface.get_blend_shape_value(0)
	core.animate_reactor(0.56)
	var next := surface.get_blend_shape_value(0)
	check(absf(next - peak) > 0.08, "%s moves during an encounter" % track)
	if sector == "xylo":
		check(peak > 0.95 and next < 0.10, "Ventricles contract and relax each beat")

func verify_contract(sector: String, orbital: bool) -> void:
	var boss := BossEncounter.new()
	boss.sector = sector
	boss.orbital = orbital
	root.add_child(boss)
	var reload := 4.8 if orbital else 3.8
	if sector == "cryo":
		reload = 6.0 if orbital else 3.5
	var launcher: BossTurret = boss.turrets[0]
	boss.advance(launcher.cooldown, PILOT, Vector3.ZERO)
	boss.advance(reload - 0.05, PILOT, Vector3.ZERO)
	check(launcher.launches == 1 and launcher.beacon.visible, "The next %s launch has a visible warning" % sector)
	boss.advance(0.06, PILOT, Vector3.ZERO)
	check(launcher.launches == 2, "The %s launcher fires again after %.1fs" % [sector, reload])
	var armor := boss.core.armor
	boss.core.receive_hit(1000)
	check(boss.core.armor == armor and is_equal_approx(boss.health_fraction(), 1), "Unbroken interlocks protect the " + sector + " reactor")
	match sector:
		"ignis":
			if orbital:
				hit(boss.thermal_emitter)
			else:
				hit(boss.parts[0])
				hit(boss.parts[1])
		"cryo":
			hit(boss.parts[0])
			if orbital:
				hit(boss.drone_bay)
			else:
				boss.advance(0.01, PILOT, Vector3.ZERO)
				check(boss.core.unlocked, "Coolant loss opens the vent immediately")
				boss.advance(4.1, PILOT, Vector3.ZERO)
				check(not boss.core.unlocked and boss.objective().contains("SEALED"), "Glacier vent reseals between opportunities")
				boss.advance(3.0, PILOT, Vector3.ZERO)
		"vespera":
			hit(boss.radars[1])
			hit(boss.radars[0])
		"xylo":
			if orbital:
				for i in [1, 2, 4]:
					hit(boss.turrets[i])
			else:
				hit(boss.parts[0])
				hit(boss.parts[1])
		"thalassa":
			hit(boss.parts[1])
			if orbital:
				hit(boss.turrets[1])
				hit(boss.turrets[4])
			else:
				hit(boss.parts[0])
		"kharon":
			if orbital:
				for turret in boss.turrets:
					hit(turret)
			else:
				boss.parts[1].receive_hit(5000)
				check(not boss.parts[1].destroyed, "The right relay resists fire while the left carries power")
				hit(boss.parts[0])
				boss.advance(0.01, PILOT, Vector3.ZERO)
				hit(boss.parts[1])
	var direct := (sector == "thalassa" and not orbital) or (sector == "kharon" and orbital)
	if direct:
		check(boss.defeated() and not boss.core.destroyed, "Ballast and magazine routes resolve immediately on the lethal subsystem hit")
	else:
		boss.advance(0.02, PILOT, Vector3.ZERO)
		check(boss.health_fraction() > 0 and boss.health_fraction() < 1 and boss.core.unlocked, "Completing the " + sector + " interlock exposes the core")
		hit(boss.core)
	check(boss.defeated() and is_zero_approx(boss.health_fraction()), "Legal subsystem strategy completes " + sector)
	check(boss.recon_bounty() == (0 if sector == "vespera" else 75), "Only intact tracking hardware grants a salvage reward")
	boss.begin_destruction()
	boss.advance(0.7, PILOT, Vector3.ZERO)
	check(boss.model.position.y < 0, "Disabled hull settles on its final trajectory")
	boss.free()

func verify_breach_mounts(sector: String, orbital: bool) -> void:
	var boss := BossEncounter.new()
	boss.sector = sector
	boss.orbital = orbital
	boss.transform = Transform3D(Basis.from_euler(Vector3(0.2, 0.7, -0.35)), Vector3(84, -12, 310))
	root.add_child(boss)
	var dish: BossPart = boss.radars[0]
	dish.receive_hit(dish.armor - 1)
	boss.advance_visuals(0.1)
	var plume := boss.breaches[dish]
	check(plume.global_position.is_equal_approx(dish.aim_point()), "Damaged dish vents at the live scanner")
	for part in boss.parts:
		part.unlocked = true
		part.receive_hit(part.armor)
	boss.advance_visuals(0.1)
	check(boss.breaches[dish] == plume and plume.global_position.distance_to(dish.global_position) < 0.002, "Destroying a smoking dish moves its emitter to the mast foot")
	var shell: MeshInstance3D = boss.model.get_child(0)
	var mesh := shell.mesh.generate_triangle_mesh()
	for part in boss.parts:
		plume = boss.breaches[part]
		var p := shell.to_local(plume.global_position)
		var touches := false
		for axis: Vector3 in [Vector3.UP, Vector3.BACK, Vector3.RIGHT]:
			if not mesh.intersect_segment(p + axis * 0.05, p - axis * 0.05).is_empty():
				touches = true
				break
		check(plume.is_visible_in_tree() and plume.get_parent() == boss.model and touches, "%s %s breach touches surviving armor" % [sector, boss.part_label(part)])
	var local_mount: Vector3 = boss.breaches[dish].position
	boss.begin_destruction()
	boss.advance(0.7, PILOT, Vector3.ZERO)
	check(boss.breaches[dish].global_position.distance_to(boss.model.to_global(local_mount)) < 0.002, "Smoke follows the rolling wreck")
	boss.advance(0.9, PILOT, Vector3.ZERO)
	check(not boss.breaches[dish].is_visible_in_tree(), "No emitter outlives the wreck")
	boss.free()

func verify_tower(sector: String) -> void:
	var tower := DestructibleTower.new()
	tower.sector = sector
	root.add_child(tower)
	await physics_frame
	await physics_frame
	var mesh := FleetArt.mesh_for("tower_" + sector, "ground")
	var points: PackedVector3Array = mesh.get_meta("fragment_vertices")
	var triangles: PackedInt32Array = mesh.get_meta("fragment_indices")
	for band in range(3):
		var sample := Vector3.ZERO
		var area := 0.0
		for i in range(0, triangles.size(), 3):
			var a := points[triangles[i]]
			var b := points[triangles[i + 1]]
			var c := points[triangles[i + 2]]
			var center := (a + b + c) / 3.0
			if (2 if center.y >= 1.55 else 1 if center.y >= -2.6 else 0) != band:
				continue
			var projected := absf((b-a).cross(c-a).z)
			if projected > area:
				area = projected
				sample = center
		var ray := PhysicsRayQueryParameters3D.create(sample + Vector3.BACK * 15, sample + Vector3.FORWARD * 15, 3)
		var contact := tower.get_world_3d().direct_space_state.intersect_ray(ray)
		check(not contact.is_empty() and contact["collider"] == tower, "Physical ray reaches %s tower band %s" % [sector, band])
		if not contact.is_empty():
			if band == 0:
				var incoming := EnemyMissile.new()
				incoming.position = sample + Vector3.BACK * 15
				incoming.direction = Vector3.FORWARD
				incoming.age = 1.0
				root.add_child(incoming)
				incoming.advance(0.4, PILOT, PILOT, 0.6)
				check(not incoming.active and tower.armor == 3, "A real hostile missile strikes tower cover before passing it")
				incoming.free()
			elif sector == "ignis":
				var heading := Vector3(0.48 if band == 1 else -0.52, 0, -1).normalized()
				var projectile: Node3D = PlasmaBolt.new() if band == 1 else PlayerTorpedo.new()
				projectile.direction = heading
				projectile.position = sample - heading * 15
				var contacts: Array[Dictionary] = []
				projectile.impacted.connect(func(result: Dictionary) -> void: contacts.append(result))
				root.add_child(projectile)
				projectile.advance(0.2)
				check(contacts.size() == 1 and contacts[0]["collider"] == tower and heading.is_equal_approx(contacts[0]["direction"]), "Player projectile supplies its actual incoming direction to the tower")
				projectile.free()
			tower.receive_hit_at(20, contact["position"], Vector3.RIGHT)
			check(tower.break_band == band and tower.stump.get_child_count() == band, "Strike leaves the matching lower structure standing")
			tower.advance(2.0)
			check(tower.has_fractured and not tower.pivot.visible, "Detached wreck completes its own fracture")
		tower.reset()
		await physics_frame
	tower.free()

func verify_wreck_seams(sector: String) -> void:
	var previous: Dictionary[Vector3, bool] = {}
	for band in 3:
		var mesh := FleetArt.mesh_for("wreck_%s_%d" % [sector, band], "ground")
		var points: PackedVector3Array = mesh.get_meta("fragment_vertices")
		var uv: PackedVector2Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
		var current: Dictionary[Vector3, bool] = {}
		var powered := false
		for i in points.size():
			current[points[i]] = true
			powered = powered or uv[i].x > 0.7
		check(not powered, "%s band %d loses power on separation" % [sector, band])
		if band > 0:
			var shared := 0
			var low := INF
			var high := -INF
			for p: Vector3 in current:
				if previous.has(p):
					shared += 1
					low = minf(low, p.y)
					high = maxf(high, p.y)
			check(shared >= 8 and high-low > 0.1 and low < DestructibleTower.JOINTS[band] and high > DestructibleTower.JOINTS[band],
				"%s band %d shares a torn rim with its neighbor" % [sector, band])
		previous = current

func verify_thalassa_ship_and_kharon_walker() -> void:
	var thalassa_boss := BossEncounter.new()
	thalassa_boss.sector = "thalassa"
	thalassa_boss.orbital = false
	root.add_child(thalassa_boss)
	var sea_course := Transform3D(Basis.from_euler(Vector3(0.21, 0.37, -0.17)), Vector3(71, 110, -352))
	thalassa_boss.configure_pursuit(Transform3D.IDENTITY, 3780, sea_course)
	var wake := thalassa_boss.tempest_wake
	var min_height := INF
	var max_height := -INF
	var floating := true
	var exposed := true
	var submerged := true
	for step in 180:
		thalassa_boss.age = 10.0 + step * 0.41
		thalassa_boss.ocean_age = 90.0 + thalassa_boss.age
		thalassa_boss.attack_brace = sin(thalassa_boss.age * 2.1)
		thalassa_boss._update_pursuit()
		var pose := sea_course.affine_inverse() * thalassa_boss.global_transform
		var tunnel := pose * Vector3(0, -5, -3.8)
		floating = floating and tunnel.y > FrontierArt.sea_frame(tunnel, thalassa_boss.ocean_age).origin.y
		for side: float in [-1.0, 1.0]:
			var keel := pose * Vector3(side * 13.6, -10.8, -3.8)
			var sea := FrontierArt.sea_frame(keel, thalassa_boss.ocean_age).origin.y
			floating = floating and keel.y < sea and pose.origin.y > sea
		min_height = minf(min_height, pose.origin.y)
		max_height = maxf(max_height, pose.origin.y)
		for feed: BossPart in thalassa_boss.parts.slice(0, 2):
			var aim := sea_course.affine_inverse() * feed.aim_point()
			exposed = exposed and aim.y > FrontierArt.sea_frame(aim, thalassa_boss.ocean_age).origin.y
		for pod: Node3D in thalassa_boss.model.get_children().slice(1):
			var jet := pose * pod.transform * Vector3(0.15, 0.05, 4.98)
			submerged = submerged and jet.y < FrontierArt.sea_frame(jet, thalassa_boss.ocean_age).origin.y
	check(floating and max_height - min_height > 1.0, "Both pontoon keels remain immersed with open water under the bridge")
	check(exposed, "Both ballast aim points stay above the swell during the pursuit")
	check(submerged and thalassa_boss.model.get_child_count() == 5, "All four waterjet outlets run below the surface")
	check(wake.visible and wake.drive.x > 0.95, "The moving boat throws spray and drives its wake")
	thalassa_boss.begin_destruction()
	thalassa_boss.advance(1.6, PILOT, Vector3.ZERO)
	check(not wake.visible, "No airborne spray remains after the hull sinks")
	thalassa_boss.free()

	# 2. Kharon Dunes Ground Boss must be the scaled-up 4-legged Kharon walker with 4 missile launchers,
	#    2 rotating rectangular marine radars, and the exact 3-stage relay->relay->core kill sequence!
	var kharon_boss := BossEncounter.new()
	kharon_boss.sector = "kharon"
	kharon_boss.orbital = false
	root.add_child(kharon_boss)
	var course := Transform3D(Basis.from_euler(Vector3(-0.14, 0.35, 0.12)), Vector3(-120, 18, 45))
	kharon_boss.configure_pursuit(Transform3D.IDENTITY, 3500, course)
	check(kharon_boss.kharon_legs.size() == 4 and kharon_boss.turrets.size() == 4 and kharon_boss.radars.size() == 2,
		"Kharon Dunes ground boss is an articulated 4-legged walker armed with 4 missile launchers and 2 radars")
	var marine_bar_ok := true
	for r in kharon_boss.radars:
		marine_bar_ok = marine_bar_ok and r.scanner.get_child(0).name == "kharon_marine_radar_bar"
	var rad_rot0 := kharon_boss.radars[0].scanner.rotation.y
	var stance_samples := 0
	var swing_samples := 0
	for step in 90:
		kharon_boss.age = 29.0 + step / 45.0
		kharon_boss.advance_visuals(1.0 / 45.0)
		kharon_boss._update_pursuit()
		for leg_entry in kharon_boss.kharon_legs:
			var shoe := leg_entry["shoe"] as Node3D
			var f_course := course.affine_inverse() * shoe.global_position
			var plane := GroundArt.surface_plane(Vector3(f_course.x, 0.0, f_course.z), "kharon", false)
			var g_y := GroundArt.surface_height(Vector3(f_course.x, 0.0, f_course.z), plane)
			if absf(f_course.y - (g_y - 0.08)) < 0.12:
				stance_samples += 1
			elif f_course.y > g_y + 1.0:
				swing_samples += 1
	check(marine_bar_ok and not is_equal_approx(kharon_boss.radars[0].scanner.rotation.y, rad_rot0),
		"Kharon walker boss mounts continuously rotating rectangular open-array marine radars")
	check(stance_samples >= 40 and swing_samples >= 20,
		"Kharon walker boss legs plant on the desert road and lift through swing recovery")
	kharon_boss.free()

func verify_turret() -> void:
	var gun := BossTurret.new()
	root.add_child(gun)
	gun.cooldown = 0.22
	gun.receive_hit(1)
	check(gun.cooldown > 1 and gun.interrupted, "A hit during the ignition window aborts that salvo")
	gun.advance(0.20, PILOT, Vector3.ZERO)
	check(gun.launches == 0, "An interrupted projectile is withheld")
	gun.advance(2, PILOT, Vector3.ZERO)
	check(gun.launches == 1 and gun.recoil == 1, "The turret recovers and visibly recoils on firing")
	gun.free()
