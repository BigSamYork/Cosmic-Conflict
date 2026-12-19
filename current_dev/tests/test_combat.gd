extends SceneTree

var failures: int = 0

func _initialize() -> void:
	call_deferred("run")

func verify_sector_tactics() -> void:
	for sector in SectorCatalog.AVAILABLE:
		var arena := MissionWorld.new()
		root.add_child(arena)
		arena.build("orbit", Transform3D.IDENTITY, sector)
		var light := arena.targets[0] as EnemyFighter
		var heavy := arena.targets[2] as EnemyFighter
		var wing := arena.targets[1] as EnemyFighter
		var handoff := wing.global_position
		wing.advance(0., Vector3.ZERO, Vector3.ZERO)
		check(wing.global_position.is_equal_approx(handoff), "%s preserves the last formation position at handoff" % sector)
		wing.advance(1. / 60., Vector3.ZERO, Vector3.ZERO)
		check(wing.global_position.distance_to(handoff) < 1., "%s has no first-frame lateral jump" % sector)
		if sector == "cryo":
			var lasers: Array[EnemyFighter] = []
			arena.laser_requested.connect(func(source: EnemyFighter) -> void: lasers.append(source))
			light.laser_cooldown = 0
			light.advance(0, light.spawn_position - light.velocity.normalized() * 80, Vector3.ZERO)
			check(lasers.is_empty(), "Dogfighters cannot fire a laser backward")
			light.advance(0, light.global_position + light.velocity.normalized() * 80, Vector3.ZERO)
			light.advance(0.01, light.global_position + light.velocity.normalized() * 80, Vector3.ZERO)
			check(lasers == [light], "A lined-up dogfighter fires down its nose once, then cools down")
		heavy.global_position = light.global_position + Vector3.RIGHT * 40
		match sector:
			"cryo":
				heavy.receive_hit(heavy.armor)
				arena.advance(0.02, Transform3D.IDENTITY)
				check(light.stun_remaining > 0, "A shattered Cryo relay stuns a nearby escort")
			"xylo":
				light.receive_hit(1)
				arena.advance(0.02, Transform3D.IDENTITY)
				check(light.armor == light.initial_armor, "A living brood nurse repairs a damaged escort")
			"vespera":
				var before := light.global_position
				light.receive_hit(1)
				check(light.global_position == before and light.guided_lockable, "Reacquiring a damaged scout does not teleport it")
				for step in 30:
					var previous := light.global_transform
					light.advance(1.0 / 60, Vector3.ZERO, Vector3.ZERO)
					check(previous.origin.distance_to(light.global_position) < 1.2 and previous.basis.get_rotation_quaternion().angle_to(light.global_basis.get_rotation_quaternion()) < 0.04, "Scout banks through its dodge without snapping")
				check(light.dodge_left.is_zero_approx(), "Scout completes its evasive roll")
			"thalassa":
				var tips := PackedVector3Array()
				light.missile_requested.connect(func(at: Vector3, _dir: Vector3) -> void: tips.append(at))
				light.cooldown = 0
				light.advance(0.1, Vector3.ZERO, Vector3.ZERO)
				check(tips.size() == 2 and tips[0].distance_to(tips[1]) > 10, "A forked salvo comes from two distinct wingtips")
			"ignis", "kharon":
				var ship := light if sector == "ignis" else heavy
				ship.phase = 0
				ship.advance(5, Vector3.ZERO, Vector3.ZERO)
				var start := ship.global_position
				ship.advance(0.5, Vector3.ZERO, Vector3.ZERO)
				var forward_travel := (ship.global_position - start).dot(ship.velocity.normalized())
				if sector == "ignis":
					check(forward_travel > ship.velocity.length() * 0.8, "Ignis interceptor surges forward during its boost")
				else:
					check(forward_travel < ship.velocity.length() * 0.25, "Kharon heavy brakes to guard its position")
		arena.free()

func run() -> void:
	verify_sector_tactics()
	var scene: PackedScene = load("res://main.tscn")
	var game: Node3D = scene.instantiate()
	root.add_child(game)
	await process_frame
	game.start_flight()
	game.pause_flight()
	game.camera.transform = Transform3D.IDENTITY
	game.cursor = root.get_visible_rect().size * 0.5
	for drone in game.targets:
		drone.collision_layer = 0
	var target: RangeTarget = game.targets[0]
	game.camera.position = Vector3(22, 17, -60)
	var course := FlightState.rail_frame(target.travel)
	var trainer_shell := target.find_children("*", "StaticBody3D", true, false)[0] as StaticBody3D
	for sign_x: float in [-1.0, 1.0]:
		var at := (sign_x * PI * 0.5 - target.phase) / 0.9
		target.animate(at)
		var model_up := target.trainer.global_basis.y
		var pos := course * Vector3(target.lane.x + sign_x * 1.3, target.lane.y + sin(at * 1.2 + target.phase) * 0.45, 0)
		check(target.global_position.is_equal_approx(pos) and trainer_shell.global_transform.is_equal_approx(target.global_transform),
			"Training bank preserves both the scheduled position and pilot collision frame")
		check(model_up.dot(course.basis.x) * sign_x < -0.12, "Training wings bank inward at each turn")
	target.animate(1.2)
	check((-target.global_basis.z).dot(target.global_position.direction_to(game.camera.global_position)) > 0.999, "Ground range ship points its bow at the displaced cockpit")
	var interceptor := EnemyFighter.new()
	interceptor.sector = "thalassa"
	interceptor.travel = 130
	interceptor.ground_pilot = game.camera
	game.add_child(interceptor)
	interceptor.animate(1.2)
	check((-interceptor.global_basis.z).dot(interceptor.global_position.direction_to(game.camera.global_position)) > 0.999, "Ground interceptor tracks the cockpit after banking and strafing")
	var salvos: Array[int] = [0]
	interceptor.missile_requested.connect(func(_at: Vector3, _direction: Vector3) -> void: salvos[0] += 1)
	interceptor.cooldown = 0
	interceptor.advance(0.1, game.camera.global_position, Vector3.ZERO)
	game.camera.position.z = -205
	interceptor.animate(2)
	interceptor.cooldown = 0
	interceptor.advance(0.1, game.camera.global_position, Vector3.ZERO)
	check(salvos[0] == 1, "Ground interceptor fires on approach and stops firing once passed")
	interceptor.free()
	game.camera.transform = Transform3D.IDENTITY
	target.transform = Transform3D(Basis.IDENTITY, Vector3(0, 0, -20))
	target.collision_layer = 2
	await physics_frame
	await physics_frame
	game.fire_primary()
	check(target.armor == 1 and game.flight.hits == 1, "Reticle ray damages a visible drone")
	check(game.impact_sprays.size() == 1 and target.scar_surfaces.size() == 1 and game.sound.last_contact_usec >= 0, "A surviving hull shows an impact burst, carries a scorch mark, and confirms the hit by sound")
	check(game.targets[1].scar_surfaces.is_empty(), "Hulls that share the training mesh do not share damage")
	if DisplayServer.get_name() != "headless":
		check(game.sound.voices.any(func(voice: AudioStreamPlayer) -> bool: return voice.stream == game.sound.contact_thuds[game.ImpactSpray.Surface.HULL]), "Native audio schedules the hull thud alongside the laser")
	check(not game.debris.is_empty() and game.debris[-1].pieces.size() == 1, "A nonlethal hit sheds a hull fragment")
	var initial_transform: Transform3D = game.debris[-1].pieces[0]["transform"]
	game.debris[-1].advance(0.1)
	var moved: Transform3D = game.debris[-1].pieces[0]["transform"]
	check(moved.origin != initial_transform.origin and moved.basis != initial_transform.basis, "Broken hull fragments drift and tumble")
	var polygon_scale: Vector3 = game.debris[-1].pieces[0]["transform"].basis.get_scale()
	game.debris[-1].advance(0.35)
	check(game.debris[-1].pieces[0]["opacity"] > 0 and game.debris[-1].pieces[0]["opacity"] < 0.8 and game.debris[-1].pieces[0]["transform"].basis.get_scale().is_equal_approx(polygon_scale), "Original polygons fade without shrinking away")
	moved = game.debris[-1].pieces[0]["transform"]
	if DisplayServer.get_name() != "headless":
		var rendered: Transform3D = game.debris[-1].solid_instances.multimesh.get_instance_transform(0)
		check(rendered.is_equal_approx(moved), "Native debris instances receive the simulated fragment transforms")
	game.fire_primary()
	check(target.destroyed and game.flight.destroyed == 1, "Second pulse disables the drone exactly once")
	check(game.debris[-1].pieces.size() > 1, "A destroyed training ship breaks into multiple pieces")
	await physics_frame
	game.fire_primary()
	check(game.flight.destroyed == 1, "Disabled drone does not award duplicate hits")
	target.destroyed = false
	target.armor = 2
	target.collision_layer = 2
	target.show()
	var cover := StaticBody3D.new()
	cover.position = Vector3(0, 0, -10)
	cover.collision_layer = 1
	var collider := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = Vector3(10, 10, 2)
	collider.shape = shape
	cover.add_child(collider)
	root.add_child(cover)
	await physics_frame
	await physics_frame
	var feedback_before: int = game.impact_sprays.size()
	var sound_before: int = game.sound.last_contact_usec
	game.fire_primary()
	check(target.armor == 2, "Solid cover blocks fire before the target")
	check(game.impact_sprays.size() == feedback_before and game.sound.last_contact_usec == sound_before, "A shot into cover produces no target damage or confirmation thud")
	target.reset()
	check(target.scar_surfaces.is_empty() and target.get_child(0).get_child(0).material_overlay == null, "Resetting a training ship removes its scorch marks")
	var tower := DestructibleTower.new()
	game.add_child(tower)
	game._strike({"collider": tower, "position": tower.global_position}, 1)
	check(game.impact_sprays.size() == feedback_before + 1 and not tower.scar_surfaces.is_empty() and tower.armor == 5, "A shaft strike confirms damage and leaves a lasting mark")
	game._strike({"collider": tower, "position": tower.to_global(Vector3(0, -4.5, 1))}, 1)
	check(game.impact_sprays.size() == feedback_before + 2 and tower.armor == 4 and game.ImpactSpray.surface_for(tower) == game.ImpactSpray.Surface.STONE, "A foundation hit also sheds grit and reduces armor")
	tower.free()
	var organ := BossPart.new()
	organ.biological = true
	game.add_child(organ)
	game.settings["reduced_effects"] = true
	for i in range(game.ImpactSpray.MAX_BURSTS + 2):
		organ.armor = 20
		game._strike({"collider": organ, "position": organ.aim_point()}, 1)
	check(organ.scar_surfaces[0].material_overlay.get_shader_parameter("organic") and game.ImpactSpray.surface_for(organ) == game.ImpactSpray.Surface.FLESH, "Living boss organs retain wounds and emit blood")
	check(game.impact_sprays.size() == game.ImpactSpray.MAX_BURSTS and game.impact_sprays[-1].multimesh.instance_count == 9, "Rapid fire caps active bursts and honors reduced effects")
	game._advance_debris(1.0)
	check(game.impact_sprays.is_empty() and not organ.scar_surfaces.is_empty(), "Wounds remain after the spray clears")
	game.settings["reduced_effects"] = false
	organ.free()
	var intercept := EnemyMissile.new()
	intercept.position = Vector3(0, 0, -6)
	game.add_child(intercept)
	await physics_frame
	await physics_frame
	game.fire_primary()
	check(not intercept.active and game.flight.interceptions == 1, "Primary fire intercepts incoming missiles")
	game.fire_primary()
	check(game.flight.interceptions == 1, "Intercepted missile is not counted twice")
	intercept.queue_free()
	var fast_missile := EnemyMissile.new()
	fast_missile.position = Vector3(-8, 0, 0)
	fast_missile.direction = Vector3.RIGHT
	fast_missile.age = 1.0
	var hits: Array[int] = [0]
	fast_missile.hit_pilot.connect(func() -> void: hits[0] += 1)
	game.add_child(fast_missile)
	fast_missile.advance(0.2, Vector3.ZERO, Vector3.ZERO)
	check(not fast_missile.active and hits[0] == 1, "Swept missile hit detects crossing the pilot between frames")
	fast_missile.advance(0.2, Vector3.ZERO, Vector3.ZERO)
	check(hits[0] == 1, "A missile only damages the pilot once")
	fast_missile.queue_free()
	var moving_pilot := Vector3(0, 12, 0)
	var velocity := Vector3(0, 0, -FlightState.SPEED)
	var led_missile := EnemyMissile.new()
	led_missile.position = Vector3(18, 5, -200)
	led_missile.direction = EnemyMissile.aim_direction(led_missile.position, moving_pilot, velocity)
	led_missile.hit_pilot.connect(game._missile_impact)
	game.add_child(led_missile)
	for _i in range(60):
		var previous_pilot: Vector3 = moving_pilot
		moving_pilot += velocity * 0.05
		led_missile.advance(0.05, previous_pilot, moving_pilot)
		if not led_missile.active:
			break
	check(game.flight.missile_hits == 1 and game.flight.shields < 100.0, "Missile leads the moving rail pilot and damages its shield")
	led_missile.queue_free()
	var turret: GroundTurret = game.turrets[0]
	turret.position = Vector3(18, 0, -150)
	turret.reset()
	var launches: Array[int] = [0]
	turret.missile_requested.connect(func(_origin: Vector3, _direction: Vector3) -> void: launches[0] += 1)
	turret.advance(GroundTurret.WARNING_TIME - 0.1, Vector3.ZERO)
	check(launches[0] == 0 and turret.beacon.visible, "Ground turret signals its attack before firing")
	turret.advance(0.2, Vector3.ZERO)
	check(launches[0] == 1, "Ground turret launches a missile at the pilot")
	for _i in range(4):
		turret.receive_hit()
	turret.advance(5.0, Vector3.ZERO)
	check(turret.destroyed and launches[0] == 1, "Destroyed turrets stop firing")
	game.resume_flight()
	for _i in range(game.MAX_MISSILES + 3):
		game._launch_missile(Vector3(0, 5, -35), Vector3.BACK)
	check(game.missiles.size() == game.MAX_MISSILES, "Missile population has a fixed performance bound")
	game.pause_flight()
	var missile_position: Vector3 = game.missiles[0].position
	await physics_frame
	await physics_frame
	check(game.missiles[0].position == missile_position, "Pause freezes incoming missiles")
	game.start_flight()
	check(game.missiles.is_empty() and game.debris.is_empty() and not game.turrets[0].destroyed and game.turrets[0].armor == 4, "Restart clears missiles/debris and restores turrets")
	game.resume_flight()
	game._notification(MainLoop.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(game.mode == game.Mode.PAUSE, "Focus loss pauses active gameplay")
	var debug_path: String = "user://debug-tools-test-%d.json" % OS.get_process_id()
	game.campaign = CampaignState.new()
	game.store = CampaignStore.new(debug_path)
	game.is_campaign = true
	game.hud.campaign = game.campaign
	game.flight.configure_campaign(game.campaign)
	game.flight.elapsed = 12.0
	game.flight.hull = 73.0
	game._toggle_debug()
	game._debug_action("credits")
	check(game.campaign.credits == 0 and game.flight.hull == 73.0, "Retired credit cheat leaves wallet and hull alone")
	check(game.flight.elapsed == 12.0 and game.mode == game.Mode.DEBUG, "Non-warp debug actions preserve the running phase")
	game._debug_action("close")
	check(game.mode == game.Mode.PAUSE, "Closing debug restores an existing pause instead of resuming combat")
	game.mode = game.Mode.FLIGHT
	var power_key := InputEventKey.new()
	power_key.physical_keycode = KEY_3
	power_key.pressed = true
	game._unhandled_input(power_key)
	check(game.flight.power_mode == "engines" and game.campaign.power_mode == "engines", "Key 3 routes power and updates the next checkpoint state")
	game.pause_flight()
	power_key.physical_keycode = KEY_1
	game._unhandled_input(power_key)
	check(game.flight.power_mode == "engines", "Paused gameplay does not accept live reactor commands")
	game._toggle_debug()
	game._debug_action("zero_heat")
	check(game.zero_heat and game.flight.zero_heat and game.campaign.assisted, "Zero-heat debug control is applied and marks the operation assisted")
	game.mode = game.Mode.FLIGHT
	game.flight.evade_cooldown = 0.0
	var shift := InputEventKey.new()
	shift.physical_keycode = KEY_SHIFT
	shift.pressed = true
	game._unhandled_input(shift)
	check(game.flight.evade_remaining > 0.0 and game.flight.evasions == 1, "Shift activates the evasive maneuver")
	for _i in range(5):
		game.campaign.record_combat_kill(20)
	var shield_before: float = game.flight.shields
	game._missile_impact()
	check(game.flight.shields == shield_before and game.flight.deflections == 1 and game.campaign.combo_kills == 5, "Active maneuver deflects missiles without shield damage or combo loss")
	game.flight.impact_cooldown = 0
	game.flight.shields = 0
	game.flight.hull = 100
	game._apply_pilot_damage("PROXIMITY IMPACT")
	check(game.flight.hull == 82 and game.campaign.combo_kills == 0, "Physical collisions still hurt during evasion and reset a hull-damage streak")
	game.campaign.record_combat_kill(20)
	game.flight.impact_cooldown = 0
	game.flight.shields = 100
	game._apply_pilot_damage("PROXIMITY IMPACT")
	check(game.campaign.combo_kills == 1, "Damage absorbed entirely by shields preserves the kill streak")
	game.pause_flight()
	var maneuver_before: float = game.flight.evade_remaining
	game._physics_process(0.5)
	check(game.flight.evade_remaining == maneuver_before, "Paused game cannot advance the evasive maneuver")
	game.mode = game.Mode.FLIGHT
	var gunship := EnemyFighter.new()
	gunship.heavy = true
	gunship.dogfight = true
	gunship.velocity = Vector3.FORWARD * 10
	gunship.spawn_frame = Transform3D.IDENTITY
	game.add_child(gunship)
	gunship.global_transform = Transform3D.IDENTITY
	game.camera.global_transform = Transform3D(Basis.IDENTITY, Vector3(0, 0, -20))
	var initial_armor: int = gunship.armor
	var initial_hits: int = game.flight.hits
	game._strike({"collider": gunship, "position": Vector3(0, 0, -8)}, 1)
	check(gunship.armor == initial_armor and game.flight.hits == initial_hits and gunship.shield_flash > 0, "Frontal gunship shield blocks primary fire without awarding a hit")
	game.camera.position = Vector3(0, 0, 20)
	game._strike({"collider": gunship, "position": Vector3(0, 0, 8)}, 1)
	check(gunship.armor == initial_armor - 1, "Primary fire damages the gunship from behind")
	gunship.age = EnemyFighter.SHIELD_OPEN_START + 0.2
	game.camera.position = Vector3(0, 0, -20)
	game._strike({"collider": gunship, "position": Vector3(0, 0, -8)}, 1)
	check(gunship.armor == initial_armor - 2, "Banking opens the shield to frontal primary fire")
	gunship.reset()
	game._strike({"collider": gunship, "position": Vector3(0, 0, -8)}, 8, true)
	check(not gunship.destroyed and gunship.stun_remaining == EnemyFighter.STUN_DURATION and not gunship.shield_active(), "Concussion hit stuns a surviving gunship and drops its shield")
	gunship.cooldown = 0
	var gunship_launches: Array[int] = [0]
	gunship.missile_requested.connect(func(_at: Vector3, _direction: Vector3) -> void: gunship_launches[0] += 1)
	gunship.advance(0.5, game.camera.position, Vector3.ZERO)
	check(gunship_launches[0] == 0 and gunship.motion_age == 0, "Stunned gunships stop moving and firing")
	gunship.age = 0
	gunship.phase = 0
	gunship.advance(1.5, Vector3(0, 0, -300), Vector3.ZERO)
	check(gunship.stun_remaining == 0 and gunship.shield_active(), "Directional shield recovers after the two-second stun")
	gunship.age = EnemyFighter.SHIELD_OPEN_START + 0.2
	game._strike({"collider": gunship, "position": gunship.position}, 2)
	var paid: int = game.campaign.credits
	var streak: int = game.campaign.combo_kills
	game._strike({"collider": gunship, "position": gunship.position}, 8)
	check(gunship.destroyed and game.campaign.credits == paid and game.campaign.combo_kills == streak, "Destroyed gunship cannot pay a reward or combo kill twice")
	gunship.queue_free()
	var colored_batch := GeometryBatch.new()
	colored_batch.box(Vector3.LEFT * 2, Vector3.ONE, Color.YELLOW, Color("#6a2520"))
	colored_batch.box(Vector3.RIGHT * 2, Vector3.ONE, Color.CYAN, Color("#20386a"))
	var colored: Node3D = colored_batch.build()
	game.add_child(colored)
	var original_colors := BreakupEffect.new()
	game.add_child(original_colors)
	original_colors.build(colored, true, Color.GREEN)
	var fills: Dictionary = {}
	var edges: Dictionary = {}
	for piece in original_colors.pieces:
		fills[piece["color"].to_html()] = true
		edges[piece["edge_color"].to_html()] = true
	check(fills.has(Color("#6a2520").to_html()) and fills.has(Color("#20386a").to_html()) and not fills.has(Color.GREEN.to_html()), "Exploded polygons retain each original hull color instead of an explosion tint")
	check(edges.has(Color.YELLOW.to_html()) and edges.has(Color.CYAN.to_html()), "Authored polygon edges retain their original trim colors")
	var color_before: Color = original_colors.pieces[0]["color"]
	original_colors.advance(2.0)
	check(original_colors.pieces[0]["color"] == color_before and original_colors.pieces[0]["opacity"] < 1, "Fading changes alpha without repainting a polygon's original RGB")
	colored.queue_free()
	original_colors.queue_free()
	game.pause_flight()
	for orbital in [false, true]:
		var capital := BossEncounter.new()
		capital.orbital = orbital
		game.add_child(capital)
		game.boss = capital
		var launches_from: Array[Vector3] = []
		capital.missile_requested.connect(func(at: Vector3, _direction: Vector3) -> void: launches_from.append(at))
		var weapon: BossTurret = capital.turrets[0]
		weapon.cooldown = GroundTurret.WARNING_TIME
		var pilot := Vector3(0, 5, 120)
		capital.advance(0.1, pilot, Vector3.ZERO)
		check(weapon.beacon.visible and launches_from.is_empty(), "Boss turret visibly warns before firing")
		capital.advance(0.95, pilot, Vector3.ZERO)
		check(launches_from.size() == 1 and launches_from[0].distance_to(weapon.head.global_position) < 6.0, "Boss missile launches from a visible turret muzzle")
		var shots_before: int = weapon.launches
		game._strike({"collider": weapon, "position": weapon.aim_point()}, weapon.armor)
		capital.advance(weapon.interval + 1.0, pilot, Vector3.ZERO)
		check(weapon.destroyed and not weapon.visible and weapon.collision_layer == 0 and weapon.launches == shots_before, "Destroying a boss turret removes its model, targeting collision, and weapon fire")
		for other in capital.turrets:
			other.receive_hit(other.armor)
		var before_silenced: int = launches_from.size()
		capital.advance(20.0, pilot, Vector3.ZERO)
		check(launches_from.size() == before_silenced and not capital.defeated(), "Destroying all optional turrets silences the boss without bypassing its reactor")
		var generator: BossPart = capital.parts[0]
		var nacelle: Node3D = generator.get_child(0)
		var collector := BreakupEffect.new()
		var intact_surfaces: Array[Dictionary] = []
		collector._collect(capital, intact_surfaces)
		check(nacelle.is_visible_in_tree() and capital.model.visible, "Shield generator belongs to a visible engine nacelle")
		game._strike({"collider": generator, "position": generator.aim_point()}, generator.armor)
		var credits_after: int = game.campaign.credits
		game._strike({"collider": generator, "position": generator.aim_point()}, 10)
		check(not nacelle.is_visible_in_tree() and capital.model.visible and not capital.core.unlocked and game.campaign.credits == credits_after, "Destroying a generator removes the whole nacelle once, leaving the hull and remaining shield intact")
		check(game.debris[-1].pieces.size() > 12 and not game.explosions.is_empty(), "Destroyed boss sections release many original polygons and an animated explosion")
		var remaining_surfaces: Array[Dictionary] = []
		collector._collect(capital, remaining_surfaces)
		check(remaining_surfaces.size() < intact_surfaces.size(), "Final capital breakup excludes ship sections that already broke away")
		collector.free()
		game.boss = null
		capital.queue_free()
	game.mode = game.Mode.PAUSE
	game.campaign.secondary = true
	game.flight.ammo = 0
	game.campaign.reward(500)
	var earned_before: int = game.campaign.earned
	game._toggle_debug()
	game._debug_action("reset_credits")
	check(game.campaign.credits == 0 and game.campaign.earned == earned_before and game.campaign.assisted, "Reset-wallet testing preserves historical earnings and marks the run assisted")
	game._debug_action("infinite_ammo")
	game.flight.secondary_cooldown = 0
	game.fire_secondary()
	check(game.infinite_ammo and game.flight.ammo == 0 and not game.torpedoes.is_empty(), "Infinite ordnance permits a fitted secondary without consuming or inventing ammo")
	game._debug_action("one_hit")
	var tough := RangeTarget.new()
	game.add_child(tough)
	tough.armor = 20
	game._strike({"collider": tough, "position": tough.global_position}, 1)
	check(tough.destroyed and game.one_hit_kill, "One-hit testing destroys an exposed target with normal weapon input")
	tough.queue_free()
	var debug_boss := BossEncounter.new()
	game.add_child(debug_boss)
	game.boss = debug_boss
	var core_health: int = debug_boss.core.armor
	game._strike({"collider": debug_boss.core, "position": debug_boss.core.aim_point()}, 1)
	check(debug_boss.core.armor == core_health, "One-hit testing does not silently bypass the normal boss shield lock")
	var credits_before: int = game.campaign.credits
	var hits_before: int = game.flight.hits
	var score_before: int = game.campaign.combat_score
	game._debug_action("kill_boss")
	check(debug_boss.defeated() and debug_boss.death_time == 0 and game.flight.hits == hits_before and game.campaign.credits == credits_before and game.campaign.combat_score == score_before, "Explicit developer boss defeat starts destruction without fake shots or combat rewards")
	debug_boss.queue_free()
	game.boss = null
	game.start_flight()
	check(not game.infinite_ammo and not game.one_hit_kill, "Returning to ordinary training clears the new testing toggles")
	game.set_process(false)
	game.set_physics_process(false)
	game.automation = "--native-fixture"
	game.normal_save_path = debug_path
	game.flight.ammo = 5
	game._toggle_debug()
	game._debug_action("rook")
	await process_frame
	await process_frame
	check(game.campaign.credits == 0 and game.campaign.ammo == 0 and not game.campaign.secondary and game.campaign.assisted, "A fresh debug operation cannot inherit stale ammunition from another flight")
	DirAccess.remove_absolute(debug_path)
	if FileAccess.file_exists(debug_path + ".tmp"):
		DirAccess.remove_absolute(debug_path + ".tmp")
	await verify_ship_contacts(game)
	print("COMBAT_TEST_FAILURES=", failures)
	game.sound.stop_all()
	await create_timer(0.1).timeout
	cover.queue_free()
	game.queue_free()
	await process_frame
	quit(failures)

func verify_ship_contacts(game: Node3D) -> void:
	game.is_campaign = true
	game.god_mode = false
	game.campaign.phase = "orbit"
	game.flight = FlightState.new()
	game.flight.configure_campaign(game.campaign)
	game.flight.hull = 100
	game.flight.shields = 100
	var bandit := EnemyFighter.new()
	game.add_child(bandit)
	var pose := Transform3D(Basis(Vector3.UP, 0.82), Vector3(6000, 1600, 2400))
	bandit.global_transform = pose
	game.director.frame = pose
	await physics_frame
	await physics_frame
	var mesh: MeshInstance3D = bandit.get_child(0).get_child(0)
	var bounds := mesh.get_aabb()
	var center := mesh.to_global(bounds.get_center())
	var right := mesh.global_basis.x.normalized()
	var clear: Vector3 = mesh.global_basis.y.normalized() * (bounds.size.y * 0.5 + game.flight.collision_radius + 0.25)
	var sweep := right * (bounds.size.x + 2)
	game._check_obstacles(center + clear + sweep, center + clear - sweep)
	check(game.flight.hull == 100 and game.flight.offset == Vector2.ZERO, "A close pass just above a rotated fighter leaves hull and flight path intact")
	var heading: Basis = game.director.frame.basis
	game._check_obstacles(center + sweep, center - sweep)
	check(game.flight.hull == 82 and game.flight.shields == 100 and game.flight.impacts == 1, "Sweeping across an actual fighter hull damages the hull through full shields")
	check(game.flight.offset.length() > 1 and game.director.frame.basis.is_equal_approx(heading), "Contact separates the hull without snapping the cockpit")
	game.director.advance("orbit", 1.0 / 60, 0, 0, game.targets, Vector2.ZERO, true)
	check(not game.director.frame.basis.is_equal_approx(heading), "Heading deflects progressively after contact")
	bandit.receive_hit(999)
	game.flight.advance(1.1, false)
	await physics_frame
	game._check_obstacles(center + sweep, center - sweep)
	check(game.flight.impacts == 1, "A destroyed ship leaves no invisible collision mesh")
	bandit.queue_free()

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
