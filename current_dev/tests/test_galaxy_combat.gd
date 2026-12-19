extends SceneTree

const Atlas := preload("res://scripts/star_atlas.gd")
const Convoy := preload("res://scripts/rescue_convoy.gd")
var failures := 0
var game: Node3D
var save_path := "user://galaxy-combat-%d.json" % OS.get_process_id()

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	verify_pursuit()
	verify_resume()
	verify_score_hoops()
	game = load("res://main.tscn").instantiate()
	game.normal_save_path = save_path
	game.automation = "--unit-fixture"
	root.add_child(game)
	await process_frame
	game.set_process(false)
	game.set_physics_process(false)
	game.automated_session = false # No test pilot steering.
	game.store = CampaignStore.new(save_path)
	game.settings["reduced_effects"] = true
	game.settings["graphics_quality"] = 0
	Engine.physics_ticks_per_second = 300
	Engine.max_fps = 60
	await verify_escort()
	await verify_tow()
	await verify_mining()
	await verify_wreckage()
	await verify_skirmish()
	await verify_security()
	await verify_live_systems()
	await verify_piracy()
	await verify_merchant_emp()
	await verify_targets()
	await verify_defense()
	await verify_defense_success()
	game.queue_free()
	await process_frame
	if FileAccess.file_exists(save_path):
		DirAccess.remove_absolute(save_path)
	print("GALAXY_COMBAT_FAILURES=", failures)
	quit(failures)

func verify_pursuit() -> void:
	for speed in [12.0, 24.0, 36.0]:
		var arena := MissionWorld.new()
		arena.wave_limit = 1
		root.add_child(arena)
		arena.build("orbit")
		arena.crossing_clock = INF
		var launches := [0]
		arena.missile_requested.connect(func(_from: Vector3, _aim: Vector3) -> void: launches[0] += 1)
		var opportunities := {}
		var pilot := Transform3D.IDENTITY
		for tick in 1000:
			pilot.origin.z -= speed * 0.1
			arena.advance(0.1, pilot)
			for fighter: EnemyFighter in arena.targets:
				fighter.advance(0.1, pilot.origin, Vector3.FORWARD * speed)
				var delta := fighter.global_position - pilot.origin
				if tick > 900 and delta.length() < 140.0 and delta.z < -absf(delta.x) and not fighter.shield_blocks(pilot.origin):
					opportunities[fighter.encounter_id] = true
		check(not arena.orbit_cleared() and arena.remaining_enemies() == 3 and launches[0] > 10,
			"Coasting past 90 seconds at %d m/s cannot bypass an armed formation" % speed)
		check(opportunities.size() == 3, "Every fighter returns to the gunsight with a vulnerable window at %d m/s" % speed)
		arena.free()

func verify_resume() -> void:
	var arena := MissionWorld.new()
	root.add_child(arena)
	arena.wave_limit = 2
	arena.defeated.assign([0, 2, 1, 4])
	arena.build("orbit")
	check(arena.wave_index == 2 and arena.remaining_enemies() == 2, "Resume skips cleared wings and individual kills")
	for fighter: EnemyFighter in arena.targets:
		check(not arena.orbit_cleared(), "Even one surviving hostile prevents departure")
		fighter.receive_hit(fighter.armor)
		arena.register_defeat(fighter)
		arena.register_defeat(fighter)
	arena._deploy_web()
	check(arena.orbit_cleared() and arena.defeated.size() == 6, "The final kill ends combat immediately, even with a web still up")
	arena.free()

func verify_score_hoops() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	pilot.phase = "asteroids"
	var wallet := pilot.credits
	var flight := FlightState.new()
	flight.configure_campaign(pilot)
	var field := MissionWorld.new()
	root.add_child(field)
	field.build("asteroids")
	for gate: Vector2 in MissionWorld.BELT_HOOPS:
		flight.distance = gate.x
		var pose := FlightDirector.asteroid_frame(gate.x).translated_local(Vector3.RIGHT * gate.y)
		field.collect_belt_hoops(0.1, pose * Vector3.BACK, pose * Vector3.FORWARD, pilot, flight)
	check(field.perfect_belt() and pilot.combat_score == 900 and pilot.credits == wallet and pilot.earned == 0,
		"Precision hoops award score only in a chart operation")
	field.free()

func enter(pilot: CampaignState) -> void:
	game.campaign = pilot
	await game._load_phase()
	await physics_frame

func verify_escort() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	pilot.voyage.jump(pilot, Atlas.HOME + 1)
	pilot.depart("ignis")
	pilot.phase = "orbit_boss"
	pilot.rescue_method = "mold"
	pilot.voyage.escort_damage = 2
	check(game.store.save_game(pilot) == OK, "A rescue has an orbital boss checkpoint")
	await enter(pilot)
	var escort: Convoy = game.rescue_convoy
	var formation := escort.global_position
	var missile := EnemyMissile.new()
	missile.position = formation + Vector3(10, 5, 8)
	game.add_child(missile)
	game.missiles.append(missile)
	game._advance_rescue_flight(2.0)
	check(escort.damage == 2 and escort.global_position.distance_to(formation) > 2.0 and not missile.active,
		"The relief ship resumes damaged, maneuvers and intercepts a missile")
	await physics_frame
	var ray := PhysicsRayQueryParameters3D.create(game.camera.global_position, escort.global_position, 7)
	var result := escort.get_world_3d().direct_space_state.intersect_ray(ray)
	var locked: bool = game._swarm_targets().any(func(target: Node3D) -> bool: return target == escort)
	check(result.get("collider") == escort and not locked,
		"Friendly hulls physically stop weapons without attracting guided locks")
	if result.get("collider") == escort:
		var wallet := pilot.credits
		game.cursor = game.camera.unproject_position(escort.global_position)
		game.hud.show_target_text = false
		game._update_contacts()
		check(game.hud.friendly_aim and game.hud.contacts.any(func(c: Dictionary) -> bool: return c.has("escort_hull")),
			"The sight warns of a friendly shot even with mission labels hidden")
		var crossing := EnemyFighter.new()
		game.add_child(crossing)
		crossing.global_position = game.camera.global_position.lerp(escort.global_position, 0.5)
		await physics_frame
		game._update_contacts()
		check(not game.hud.friendly_aim, "A pulse can safely engage a light fighter crossing the friendly sightline")
		game.flight.primary_level = 2
		game._update_contacts()
		check(game.hud.friendly_aim and not crossing.destroyed and escort.damage == 2,
			"The tachyon sight warns about penetrating through that fighter without dealing preview damage")
		game.flight.primary_level = 0
		crossing.free()
		await physics_frame
		game.fire_primary()
		check(pilot.voyage.escort_damage == 3 and pilot.credits < wallet and pilot.voyage.wanted > 0 and game.flight.hits == 0,
			"A friendly hit creates a bounty and fine without improving accuracy")
		var saved := CampaignStore.new(save_path)
		check(saved.load_game() == OK and saved.state.voyage.escort_damage == 3 and saved.state.credits == pilot.credits and saved.state.voyage.wanted == pilot.voyage.wanted,
			"Friendly damage and its fine are durable before a boss dies")
		pilot.voyage.add_cargo(pilot.ship, "scrap", 1)
		game.flight.hull -= 10
		game._strike(result, Convoy.HULL)
		game._strike(result, 1)
		check(escort.destroyed and escort.collision_layer == 0 and not escort.visible and pilot.voyage.escort_damage == Convoy.HULL and pilot.stats.enemies == 0,
			"Losing an escort removes its hull and protection without awarding a kill")
		check(saved.load_game() == OK and saved.state.escort_lost() and saved.state.voyage.warrants == pilot.voyage.warrants and saved.state.voyage.hold_used() == 0 and saved.state.hull == pilot.hull,
			"Reloading a lost convoy preserves penalties without duplicating salvage or stacking damage from a replayed boss")
		pilot = saved.state
		await enter(pilot)
		check(game.rescue_convoy.destroyed and game.hud.phase_title.contains("ESCORT LOST") and not game._phase_complete(),
			"The lost vessel remains gone and the boss still blocks escape")
		pilot.dock(true, true, 53)
		check(pilot.last_result == "escort_lost" and pilot.cleared_sectors.is_empty() and pilot.home_manifest.is_empty() and pilot.hull == 53 and pilot.voyage.wanted > 0,
			"A failed evacuation grants no sector or arrival credit but returns the survivor to port")
		check(pilot.depart("ignis").is_empty() and pilot.voyage.escort_damage == 0 and pilot.voyage.wanted > 0,
			"Retry assigns a fresh convoy while preserving the warrant")

	pilot = preload("res://tests/pilot_fixture.gd").docked()
	var site: int = Atlas.RESCUES.find_key("xylo")
	pilot.voyage.system_id = site
	pilot.voyage.visited.append(site)
	pilot.voyage.visit(pilot, 0)
	pilot.depart("xylo")
	pilot.phase = "asteroids"
	pilot.rescue_method = "pallet"
	pilot.xylo_reeds = "pallet"
	check(game.store.save_game(pilot) == OK, "The clinic enters the hive with a valid phase checkpoint")
	await enter(pilot)
	escort = game.rescue_convoy
	game._strike({"collider": escort, "position": escort.global_position}, 2)
	var clinic := CampaignStore.new(save_path)
	check(clinic.load_game() == OK and clinic.state.voyage.escort_damage == 2, "Clinic damage persists before leaving the hive")
	await enter(clinic.state)
	check(game.rescue_convoy.damage == 2 and not game.rescue_convoy.destroyed and game.flight.distance == 0,
		"Reloading the belt restarts the route with the damaged clinic boat")

func verify_tow() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	var site: int = Atlas.RESCUES.find_key("thalassa")
	pilot.voyage.system_id = site
	pilot.voyage.visited.append(site)
	pilot.voyage.visit(pilot, 0)
	pilot.depart("thalassa")
	pilot.phase = "orbit_boss"
	await enter(pilot)
	var tow: Convoy = game.rescue_convoy
	var view: Camera3D = game.camera
	game._advance_rescue_flight(2.0)
	var warning := EnemyMissile.new()
	game.add_child(warning)
	warning.global_position = view.to_global(Vector3(8, 0, 12))
	game.missiles.append(warning)
	await physics_frame
	game.cursor = view.unproject_position(tow.section.global_position)
	game._update_contacts()
	check(game.hud.incoming.size() == 1 and game.hud.incoming[0].x > root.get_visible_rect().end.x,
		"Missiles behind the canopy get a bearing at the edge instead of an aimable target")
	check(game.hud.friendly_aim and tow.tow_screen_bounds(view).has_point(game.cursor),
		"The separate maintenance trailer has a visible friendly marker and a physical hull")
	var clear := true
	for tick in 25:
		tow.advance(1, game.director.frame, false)
		await physics_frame
		var lane := PhysicsRayQueryParameters3D.create(view.global_position, view.to_global(Vector3(-50, 8, -150)), 7)
		if tow.get_world_3d().direct_space_state.intersect_ray(lane).get("collider") == tow:
			clear = false
	check(clear, "Thalassa's tug and trailer clear the cruiser's port battery after joining formation")

func verify_mining() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	var wallet := pilot.credits
	check(pilot.voyage.accept(pilot, "mining").is_empty() and pilot.voyage.begin_run(pilot, "mining").is_empty(), "The starting port offers a mining job")
	await enter(pilot)
	var belt: MissionWorld = game.mission_world
	var first: Asteroid = belt.targets[0]
	var next_position: Vector3 = belt.targets[4].global_position
	belt.advance(35, game.director.frame, 1000)
	check(belt.mining and belt.pirates.is_empty() and belt.crossing == null and belt.belt_hoops == null and first.mineral,
		"A dedicated belt carries ore without spawning mission traffic")
	# Hold the line while aiming at the vein, then move the stick to the
	# deposit's lane and coast through it. No scripted damage or pickups.
	game.fire_armed = true
	Input.action_press("precision_hold")
	Input.action_press("primary")
	for tick in 24:
		await physics_frame
		game.cursor = game.camera.unproject_position(first.global_position)
		game._physics_process(1.0 / 30)
		if first.destroyed:
			break
	Input.action_release("primary")
	Input.action_release("precision_hold")
	check(first.destroyed and pilot.voyage.contract.mined == 0 and pilot.voyage.hold_used() == 0 and game.mineral_pickups.size() == 1,
		"Pulse fire breaks a gold vein without automatically loading ore")
	var frame := belt.asteroid_course * FlightDirector.asteroid_frame(first.travel)
	var lane := frame.affine_inverse() * first.global_position
	game.cursor = root.get_visible_rect().size * 0.5 * (Vector2.ONE + Vector2(lane.x / 37.0, -lane.y / 8.6))
	for tick in 50:
		await physics_frame
		game._physics_process(1.0 / 30)
		if game.flight.distance >= first.travel:
			break
	check(not pilot.tractor and pilot.voyage.contract.mined == 1 and pilot.voyage.cargo.get("ore") == 1 and pilot.credits == wallet and game.flight.impacts == 0,
		"A clean manual pass loads a core and advances the contract without direct payment or unavoidable fragment damage")
	var checkpoint_distance: float = game.flight.distance
	game.flight.add_external_heat(100)
	game._save_space_progress()
	var store := CampaignStore.new(save_path)
	check(store.load_game() == OK and store.state.voyage.defeated == [0], "Checkpoint records the recovered deposit")
	if store.state == null:
		return
	pilot = store.state
	await enter(pilot)
	belt = game.mission_world
	check(game.flight.overheat_remaining == FlightState.OVERHEAT_DURATION and game.flight.heat == 100,
		"A mining checkpoint cannot skip an overheat vent")
	check(is_equal_approx(game.flight.distance, checkpoint_distance) and belt.targets[0].deposit_id == 1 and belt.targets[3].global_position.is_equal_approx(next_position),
		"Reload restores progress and leaves every other rock in its original position")
	var second: Asteroid = belt.targets[3]
	pilot.tractor = true
	pilot.voyage.add_cargo(pilot.ship, "grain", 3)
	game._strike({"collider": second, "position": second.global_position}, second.armor, false, false)
	game._advance_salvage(0.1, second.global_position, second.global_position)
	check(pilot.voyage.contract.mined == 1 and game.mineral_pickups.size() == 1 and pilot.voyage.hold_used() == 4, "A full hold blocks both collection and quest credit")
	pilot.voyage.remove_cargo("grain", 1)
	game._clear_debris()
	await physics_frame
	var center := belt.asteroid_course * FlightDirector.asteroid_frame(second.travel)
	game._advance_salvage(0.2, center.origin, center.origin)
	check(pilot.voyage.contract.mined == 2 and pilot.voyage.cargo.ore == 2 and game.mineral_pickups.is_empty(), "Tractor retrieves a core from outside manual reach")
	pilot.voyage.finish_run(pilot)
	check(not pilot.voyage.to_dict().has("flight_systems"), "Docking clears the flight timers")
	check(pilot.voyage.jobs_done == 1 and pilot.voyage.contract.is_empty() and not pilot.voyage.cargo.has("ore") and pilot.credits > wallet,
		"Docking once exchanges fresh ore for the agreed payment")

func verify_wreckage() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	pilot.voyage.jump(pilot, Atlas.HOME + Atlas.WIDTH)
	await enter(pilot)
	var wallet := pilot.credits
	game.salvage_rng.seed = 5723
	var target: EnemyFighter = game.targets[0]
	for i in 24:
		game._drop_wreckage(target, Vector3(0, i * 10, -10))
	check(game.mineral_pickups.size() > 0 and game.mineral_pickups.size() < 24, "Only some wrecks release salvage")
	var pickup: MineralPickup = game.mineral_pickups[0]
	game._advance_salvage(0.1, pickup.global_position, pickup.global_position)
	var spare := SupplyPickup.new()
	game.add_child(spare)
	spare.advance(0.1, Vector3.ZERO, Vector3.ZERO, true, pilot, game.flight)
	spare.free()
	check(pilot.voyage.cargo.get("scrap") == 2 and pilot.credits == wallet and pilot.earned == 0 and game.flight.shields == 0,
		"Wreckage and spare parts enter the same hold without creating credits or a shield")

func verify_skirmish() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	check(pilot.voyage.jump(pilot, Atlas.HOME + Atlas.WIDTH).is_empty() and pilot.voyage.threat == "Pirates", "Pirates intercept the approach before docking")
	var wallet := pilot.credits
	await enter(pilot)
	var field: MissionWorld = game.mission_world
	field.event_rng.seed = 1024
	field.crossing_clock = 11.5
	var flight: FlightState = game.flight
	check(field.pursuit == null and field.wave_limit == 1 and is_inf(flight.duration) and not flight.autopilot_fitted and flight.max_shields == 0.0 and flight.primary_level == 0 and not game.god_mode and not game.one_hit_kill,
		"The starter Rook faces a kill objective without a timer, deflectors or flight assistance")
	# Feed the real mouse/trigger path at 30 Hz. A physics frame between
	# shots updates the moving hulls in Godot's collision broad phase.
	Input.action_press("precision_hold")
	flight.heat_governor = true
	game.fire_armed = true
	var initial := field.remaining_enemies()
	for tick in 1200:
		await physics_frame
		point_guns(flight, game.camera)
		game._physics_process(1.0 / 30)
		if game.mode != game.Mode.FLIGHT:
			break
	Input.action_release("primary")
	Input.action_release("precision_hold")
	check(field.orbit_cleared() and flight.hull > 0 and pilot.stats.enemies == initial and flight.hits >= 30 and pilot.credits == wallet,
		"Normal pulse guns clear the raid with every hostile destroyed and no cash bounty")
	await process_frame
	check(game.campaign.phase == "market" and game.campaign.cleared_sectors.is_empty() and game.campaign.voyage.run.is_empty(),
		"Victory docks at the chosen system without completing a story sector")

func verify_security() -> void:
	var previous_armor := 6
	var previous_damage := EnemyMissile.DAMAGE
	var previous_interval := 3.0
	for level in [PursuitWing.Force.POLICE, PursuitWing.Force.TACTICAL, PursuitWing.Force.NAVY]:
		var pilot := preload("res://tests/pilot_fixture.gd").docked()
		pilot.reward(650)
		check(pilot.purchase("shield") == "", "Fit a basic shield generator")
		var v := pilot.voyage
		if level == PursuitWing.Force.NAVY:
			v.board.enlist(v, 0)
			v.board.service[0] = 4
			v.board.completed = 3
		check(v.jump(pilot, Atlas.HOME - 1) == "", "Reach Caph")
		v.record_crime(3 if level == PursuitWing.Force.TACTICAL else 1)
		check(v.jump(pilot, Atlas.HOME - Atlas.WIDTH) == "", "Altair enforces warrants from other systems")
		await enter(pilot)
		var field: MissionWorld = game.mission_world
		var orders := field.pursuit
		var lead: EnemyFighter = field.targets[0]
		check(orders != null and orders.force == level and field.remaining_enemies() == (level + 2) * 3,
			"Escalating security response, including a blockade taking precedence over a warrant")
		check(lead.pursuit == orders and lead.armor > previous_armor and orders.laser_interval < previous_interval,
			"Better protected ships make more frequent firing passes")
		previous_armor = lead.armor
		previous_interval = orders.laser_interval
		var warhead := 0.0
		# No shots fired by the pilot. Only real aim and projectile hits
		# can damage the generator, and the opening second is safe.
		for tick in 150:
			await physics_frame
			game._physics_process(1.0 / 30)
			if tick == 29:
				check(game.flight.impacts == 0, "Time to react before taking fire")
			if not game.missiles.is_empty():
				warhead = game.missiles[0].damage
		check(lead.pursuing and field.wave_index == 2 and field.targets.size() == 6 and game.flight.impacts >= 2,
			"The first wing closes and backs up the next one under live fire")
		check(warhead > previous_damage and warhead == orders.missile_damage, "Escalating warheads reach the missiles in flight")
		previous_damage = warhead
		if level == PursuitWing.Force.NAVY:
			var checkpoint := pilot.to_dict()
			checkpoint.voyage.defeated = range(11)
			var loaded := CampaignState.new()
			check(loaded.restore(checkpoint).is_empty(), "Restore the last naval gunship")
			await enter(loaded)
			field = game.mission_world
			var survivor: EnemyFighter = field.targets[0]
			check(field.remaining_enemies() == 1 and survivor.heavy and survivor.encounter_id == 11 and survivor.pursuit.force == level,
				"Reload skips cleared flights without demoting the fleet")
			for tick in 60:
				survivor.advance(1.0 / 30, game.camera.global_position, Vector3.ZERO)
			check(survivor.pursuing, "The surviving gunship has started its run")
			survivor.stun()
			var position := survivor.global_position
			var cooldown := survivor.cooldown
			survivor.advance(0.5, game.camera.global_position, Vector3.ZERO)
			check(not survivor.shield_active() and survivor.global_position == position and survivor.cooldown == cooldown,
				"EMP still opens naval shields and stops pursuit and launchers")

func verify_live_systems() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	pilot.reward(5000)
	pilot.purchase("shield")
	pilot.purchase("secondary")
	pilot.voyage.intercept(pilot, "fugitive")
	await enter(pilot)
	var flight: FlightState = game.flight
	flight.impact("INCOMING", 70.0)
	flight.request_shield_surge()
	flight.request_evasion()
	flight.change_throttle(-1)
	flight.heat_governor = true
	flight.advance_primary(0.05, true)
	game.fire_secondary()
	game.pause_flight()
	var store := CampaignStore.new(save_path)
	check(store.load_game() == OK and store.state.voyage.flight_systems.has("surge_remaining"),
		"Pausing a live encounter saves the surge cost with the restored shields")
	if store.state == null:
		return
	await enter(store.state)
	var resumed: FlightState = game.flight
	check(resumed.surge_remaining == FlightState.SURGE_RECHARGE and resumed.recharge_delay == FlightState.SHIELD_RECOVERY_DELAY
		and resumed.evade_cooldown == FlightState.EVADE_COOLDOWN and resumed.throttle_percent == 90,
		"Shield recovery, maneuver cooldown and throttle survive an orbital reload")
	check(resumed.heat == flight.heat and resumed.heat_governor and resumed.fire_cooldown > 0 and resumed.secondary_cooldown > 0,
		"Reloading keeps thermal and weapon lockouts")
	resumed.request_shield_surge()
	check(resumed.shields == flight.shields and not resumed.request_barrel_roll().is_empty(),
		"Reloading cannot stack another shield surge or roll")
	for invalid in [{"heat": INF}, {"surge_remaining": -1}, {"evade_cooldown": 10}, {"autopilot_active": true},
			{"throttle_percent": 0}, {"max_hull": 500}]:
		var data := store.state.to_dict()
		data.voyage.flight_systems = invalid
		check(not CampaignState.new().restore(data).is_empty(), "Reject invalid flight systems " + str(invalid))
	var legacy := store.state.to_dict()
	legacy.voyage.erase("flight_systems")
	check(CampaignState.new().restore(legacy).is_empty(), "Old orbital checkpoints load without timer data")
	store.state.eject()
	check(not store.state.voyage.to_dict().has("flight_systems"), "A lost hull leaves no active cooldowns")

func point_guns(flight: FlightState, camera: Camera3D) -> void:
	var point := Vector3.INF
	var priority := INF
	for missile: EnemyMissile in game.missiles:
		if not missile.active or missile.diverted:
			continue
		var distance := missile.global_position.distance_to(camera.global_position)
		if distance < 37 and flight.evade_cooldown <= 0:
			flight.request_evasion()
		if distance < 150 and distance < priority and camera.is_position_in_frustum(missile.global_position):
			priority = distance
			point = missile.global_position
	if point == Vector3.INF:
		for target: RangeTarget in game.targets:
			if not target is EnemyFighter or target.destroyed or target.shield_blocks(camera.global_position):
				continue
			var weight: int = -1 if target.assault_target != null else target.armor
			if weight < priority and camera.is_position_in_frustum(target.global_position):
				priority = weight
				point = target.global_position
	if point == Vector3.INF:
		Input.action_release("primary")
	else:
		game.cursor = camera.unproject_position(point)
		Input.action_press("primary")

func verify_piracy() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	var v := pilot.voyage
	v.intercept(pilot, "trader")
	await enter(pilot)
	var trader: EnemyFighter = game.targets[0]
	var start := trader.global_position
	trader.advance(1.0, game.camera.global_position, Vector3.FORWARD * 24)
	check(trader.merchant and game.targets.size() == 1 and game.missiles.is_empty() and trader.global_position.distance_to(start) > 20,
		"A lone unarmed trader attempts to outrun the pursuer")
	pilot.tractor = true
	game._strike({"collider": trader, "position": trader.global_position}, trader.armor, false, false)
	var first: MineralPickup = game.mineral_pickups[0]
	game._advance_salvage(0.5, first.global_position, first.global_position)
	check(v.hold_used() == 0 and game.mineral_pickups.size() == 4 and not game._phase_complete() and pilot.stats.enemies == 0 and pilot.combat_score == 0,
		"A tractor alone cannot capture freight and the civilian kill earns no combat score")
	game._advance_salvage(2.5, start, start)
	check(game._phase_complete() and v.hold_used() == 0, "The looting phase ends when the unattended wreck disperses")
	v.finish_run(pilot)
	check(v.wanted > 0 and v.wanted_here(v.system_id), "The attack on civilian traffic is recorded")

	v.scoops = true
	pilot.tractor = false
	v.intercept(pilot, "trader")
	await enter(pilot)
	var flight: FlightState = game.flight
	flight.change_throttle(1)
	game.fire_armed = true
	Input.action_press("precision_hold")
	for tick in 250:
		await physics_frame
		point_guns(flight, game.camera)
		game._physics_process(1.0 / 30)
		if game.mission_world.orbit_cleared():
			break
	Input.action_release("primary")
	Input.action_release("precision_hold")
	check(game.mission_world.orbit_cleared() and flight.hits > 1 and game.mineral_pickups.size() == 4 and not game._phase_complete(),
		"Ordinary guns can hit the evasive hauler and expose its manifest before leaving combat")
	if game.mineral_pickups.is_empty():
		return
	first = game.mineral_pickups[0]
	game._advance_salvage(0.1, first.global_position, first.global_position)
	# Miss the remaining pods, then checkpoint just before their expiry.
	first = game.mineral_pickups[0]
	game.camera.global_position = first.global_position + Vector3(120, 24, -500)
	game._advance_salvage(25.1, game.camera.global_position, game.camera.global_position)
	var bearing: Vector3 = game.camera.to_local(first.global_position)
	var remaining := first.lifetime - first.age
	game._save_space_progress()
	var store := CampaignStore.new(save_path)
	check(store.load_game() == OK and store.state.voyage.loot.size() == 3 and store.state.voyage.defeated == [0],
		"The saved manifest excludes already scooped freight")
	if store.state == null:
		return
	var old := store.state.to_dict()
	old.voyage.erase("canisters")
	var legacy := CampaignState.new()
	check(legacy.restore(old).is_empty(), "A previous version's canister manifest remains loadable")
	await enter(legacy)
	check(game.mineral_pickups.size() == 3, "Older saves recover exactly the outstanding goods")
	var invalid := store.state.to_dict()
	invalid.voyage.canisters.capsule.age = MineralPickup.CARGO_LIFETIME
	check(not CampaignState.new().restore(invalid).is_empty(), "Reject expired cargo")
	invalid = store.state.to_dict()
	invalid.voyage.canisters.capsule.z = NAN
	check(not CampaignState.new().restore(invalid).is_empty(), "Reject invalid cargo positions")
	invalid = store.state.to_dict()
	invalid.voyage.canisters.erase("capsule")
	check(not CampaignState.new().restore(invalid).is_empty(), "Positions must match every remaining canister")
	await enter(store.state.copy())
	first = game.mineral_pickups[0]
	check(game.camera.to_local(first.global_position).is_equal_approx(bearing) and is_equal_approx(first.lifetime - first.age, remaining),
		"Reloading cannot move missed freight into the flight path or restart its timer")
	game._advance_salvage(remaining + 0.01, game.camera.global_position, game.camera.global_position)
	check(game._phase_complete() and game.campaign.voyage.hold_used() == 1 and game.campaign.voyage.loot.is_empty(),
		"Missed cargo expires on the original deadline without awarding freight")
	pilot = store.state
	v = pilot.voyage
	await enter(pilot)
	check(game.mission_world.orbit_cleared() and game.mineral_pickups.size() == 3 and not game._phase_complete(),
		"Restoring the wreck neither respawns the trader nor forfeits the remaining containers")
	pilot.tractor = true
	first = game.mineral_pickups[0]
	var approach: Vector3 = first.global_position - game.camera.global_basis.z * 17
	game._advance_salvage(0.4, approach, approach)
	check(game._phase_complete() and v.loot.is_empty() and v.hold_used() == 4 and v.cargo.get("capsule") == 1 and v.cargo.get("grain") == 1,
		"Fitted scoops and tractor retrieve the remaining cargo including exactly one escape pod")

func verify_merchant_emp() -> void:
	for scoops in [false, true]:
		var pilot := preload("res://tests/pilot_fixture.gd").docked()
		pilot.reward(7000)
		pilot.purchase("emp")
		pilot.purchase("ammo")
		if scoops:
			pilot.purchase("scoops")
		var wallet := pilot.credits
		var v := pilot.voyage
		v.jump(pilot, Atlas.HOME - 1)
		v.jump(pilot, Atlas.HOME)
		var departure := v.board.elapsed
		v.intercept(pilot, "trader")
		await enter(pilot)
		var trader: EnemyFighter = game.targets[0]
		game.fire_secondary()
		check(trader.stun_remaining > 0 and not v.merchant_disabled and game.mineral_pickups.is_empty(),
			"An ordinary long-range EMP only stuns the fleeing merchant")
		game.cursor = game.get_viewport().get_visible_rect().size * 0.5
		for tick in 48:
			game._physics_process(1.0 / 30)
		game._update_contacts()
		check(game.hud.contacts.any(func(c: Dictionary) -> bool: return "EMP IN RANGE" in c.get("label", "")),
			"An armed pilot sees when the trader is close enough to disable")
		game.fire_secondary()
		check(v.merchant_disabled and game.mission_world.orbit_cleared() and trader.visible and not trader.destroyed and trader.collision_layer == 0,
			"A close EMP leaves the freighter intact and out of combat")
		check(game.mineral_pickups.size() == 3 and not v.loot.has("capsule") and not v.disable_merchant(),
			"A surrender releases only cargo, exactly once")
		if game.mineral_pickups.size() != 3:
			return
		var store := CampaignStore.new(save_path)
		check(store.load_game() == OK and store.state.voyage.merchant_disabled and store.state.ammo == 0 and
			is_equal_approx(store.state.voyage.board.elapsed, departure + 1.6), "Surrender saves the ammunition cost and encounter clock immediately")
		var at: Vector3 = game.mineral_pickups[0].global_position
		if scoops:
			game._advance_salvage(0.2, at, at)
			game._save_space_progress()
			check(store.load_game() == OK and store.state.voyage.hold_used() == 1 and store.state.voyage.canisters.size() == 2,
				"One recovered container leaves two in space")
			if store.state == null:
				return
			var invalid := store.state.to_dict()
			invalid.voyage.loot.append("capsule")
			invalid.voyage.erase("canisters")
			check(not CampaignState.new().restore(invalid).is_empty(), "An intact freighter cannot leave an escape pod")
			await enter(store.state)
			check(game.targets.is_empty() and game.mineral_pickups.size() == 2, "Reload restores only the remaining containers")
			for pickup: MineralPickup in game.mineral_pickups.duplicate():
				game._advance_salvage(0.1, pickup.global_position, pickup.global_position)
		else:
			game._advance_salvage(2.6, at, at)
		check(game._phase_complete(), "Depleting or missing the cargo ends the interception")
		game._physics_process(1.0 / 30)
		await process_frame
		var docked: CampaignState = game.campaign
		check(game.sequence == "port_return" and game.passage.terminal == game.mission_world.local_port, "Interceptions without a launch cinematic still fly back to port")
		var expected := {"grain": 1, "alloy": 1, "meds": 1} if scoops else {}
		check(docked.phase == "market" and docked.voyage.cargo == expected and docked.credits == wallet and docked.stats.enemies == 0,
			"Only fitted scoops recover the goods, with no cash or kill credit")
		check(docked.voyage.wanted == 1 and docked.voyage.wanted_here(Atlas.HOME) and docked.voyage.standing[0] == -1 and
			docked.voyage.message.begins_with("Piracy") and not docked.voyage.merchant_disabled, "Nonlethal piracy incurs a lesser local warrant")

func verify_targets() -> void:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	pilot.reward(pilot.price("emp"))
	pilot.purchase("emp")
	var v := pilot.voyage
	v.intercept(pilot, "fugitive")
	await enter(pilot)
	check(game.mission_world.remaining_enemies() == 1 and game.hud.objective.contains("NO WARRANT"),
		"An unlicensed attack shows the missing warrant before firing")
	v.scanner = true
	await enter(pilot)
	var arena: MissionWorld = game.mission_world
	var mark: EnemyFighter = arena.targets[0]
	check(game.hud.objective.contains("VERIFIED") and arena.contact_label(mark).contains(v.callsign.to_upper()) and arena.contact_label(mark).contains("HP"),
		"A scanner identifies the fugitive and verifies a legal bounty")
	var wallet := pilot.credits
	mark.global_position = game.camera.to_global(Vector3(0, 0, -50))
	game.fire_secondary()
	check(mark.stun_remaining > 0 and arena.remaining_enemies() == 1 and game.mineral_pickups.is_empty(),
		"Even at close range an EMP only stuns a fugitive")
	mark.receive_hit(mark.armor)
	v.finish_run(pilot)
	check(pilot.credits > wallet and v.wanted == 0, "A scanned fugitive pays a lawful bounty")
	v.encounter = "assassin"
	v.callsign = "Kite Wolf"
	v.threat = "Escort wing"
	v.begin_run(pilot, "skirmish")
	await enter(pilot)
	arena = game.mission_world
	mark = arena.targets[0]
	var escort: EnemyFighter = arena.targets[1]
	check(arena.remaining_enemies() == 3 and arena.contact_label(mark).contains("KITE WOLF") and arena.contact_label(escort).contains("HEAVY ESCORT") and escort.heavy,
		"An assassination encounter identifies the mark separately from heavy escorts")
	mark.receive_hit(mark.armor)
	arena.advance(0.1, game.director.frame)
	game._update_space_objective()
	check(game.hud.objective.contains("TARGET DOWN") and not game._phase_complete(), "Assassinating the mark leaves the remaining escorts to fight")

func defense_posting() -> CampaignState:
	var pilot := preload("res://tests/pilot_fixture.gd").docked()
	var v := pilot.voyage
	check(v.board.enlist(v, 0).is_empty() and v.board.sign(pilot, "defense").is_empty() and v.jump(pilot, v.board.target()).is_empty() and v.intercept(pilot, "defense").is_empty(),
		"Astra's first naval escort posting can be reached and started in a stock Rook")
	return pilot

func verify_defense() -> void:
	var pilot := defense_posting()
	var v := pilot.voyage
	var wallet := pilot.credits
	v.defense_damage = 84
	await enter(pilot)
	var arena: MissionWorld = game.mission_world
	var ally: Convoy = arena.convoy
	arena.advance(0.1, game.director.frame)
	var attacker: EnemyFighter = arena.targets[2]
	check(ally.damage == 84 and ally.callsign == v.board.active.contact and attacker.assault_target == ally and arena.remaining_enemies() == 6,
		"The bomber acquires the named station tender with its previous hull damage")
	attacker.global_position = ally.global_position + Vector3.RIGHT * 38
	attacker.look_at(ally.global_position)
	await physics_frame
	game._fire_enemy_laser(attacker)
	check(v.defense_damage == 92 and not game._phase_complete(), "An unobstructed hostile laser hits the escort")
	attacker.receive_hit(attacker.armor)
	arena.advance(0.1, game.director.frame)
	var replacement: EnemyFighter = arena.targets[0]
	check(replacement.assault_target == ally, "A surviving raider takes over the attack when the bomber is destroyed")
	replacement.global_position = ally.global_position + Vector3.RIGHT * 38
	replacement.look_at(ally.global_position)
	await physics_frame
	game._fire_enemy_laser(replacement)
	check(v.defense_damage == 100 and ally.destroyed and not game._phase_complete() and not arena.orbit_cleared() and v.wanted == 0,
		"Losing the tender to enemy fire does not skip the battle or penalize the pilot for friendly fire")
	var saved := CampaignStore.new(save_path)
	check(saved.load_game() == OK and saved.state.voyage.defense_damage == 100 and saved.state.voyage.defeated == [2],
		"Station defense records the failed objective and bomber destruction together")
	await enter(saved.state)
	arena = game.mission_world
	arena.advance(0.1, game.director.frame)
	game._update_space_objective()
	check(game.hud.objective.contains("TENDER LOST") and arena.remaining_enemies() == 5 and not game._phase_complete(),
		"Reloading a failed defense still requires surviving both remaining wings")
	for i in 2:
		for fighter: EnemyFighter in arena.targets:
			fighter.receive_hit(fighter.armor)
		arena.advance(0.1, game.director.frame)
	check(game._phase_complete() and arena.defeated.size() == 6, "The last raider releases the pilot for debrief")
	game._finish_phase()
	check(game.campaign.phase == "market" and game.campaign.voyage.board.failed == 1 and game.campaign.voyage.board.completed == 0 and game.campaign.credits == wallet,
		"Clearing the wing after losing the tender settles a failure and pays nothing")

func verify_defense_success() -> void:
	var pilot := defense_posting()
	var v := pilot.voyage
	var wallet := pilot.credits
	var pay: int = v.board.active.pay
	await enter(pilot)
	var field: MissionWorld = game.mission_world
	field.event_rng.seed = 1024
	field.crossing_clock = 11.5
	game.fire_armed = true
	game.flight.heat_governor = true
	Input.action_press("precision_hold")
	for tick in 1350:
		await physics_frame
		point_guns(game.flight, game.camera)
		game._physics_process(1.0 / 30)
		if game.mode != game.Mode.FLIGHT:
			break
	Input.action_release("primary")
	Input.action_release("precision_hold")
	check(field.orbit_cleared() and field.defeated.size() == 6 and game.flight.hull > 0 and v.defense_damage > 0 and v.defense_damage < 100 and v.wanted == 0 and pilot.credits == wallet,
		"Ordinary pulse fire can save the tender under attack without friendly fire or per-kill payment")
	await process_frame
	check(game.campaign.phase == "market" and game.campaign.voyage.board.completed == 1 and game.campaign.credits == wallet + pay,
		"The surviving escort earns its posted award on docking")

func check(condition: bool, label: String) -> void:
	if condition:
		print("PASS: ", label)
	else:
		failures += 1
		push_error("FAIL: " + label)
