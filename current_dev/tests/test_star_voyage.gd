extends SceneTree
const Atlas := preload("res://scripts/star_atlas.gd")
const Voyage := preload("res://scripts/star_voyage.gd")
const Jobs := preload("res://scripts/cantina_jobs.gd")
const HOME := Atlas.HOME
var failures := 0

func _initialize() -> void:
	chart()
	cantina_visits()
	detours()
	mission_route()
	freight()
	escape_pods()
	contracts()
	shipyard()
	legacy_rescues()
	saves()
	print("STAR_VOYAGE_FAILURES=", failures)
	quit(1 if failures else 0)

func check(ok: bool, description: String) -> void:
	if not ok:
		failures += 1
		push_error(description)

func fresh() -> CampaignState:
	var state := preload("res://tests/pilot_fixture.gd").docked()
	return state

func round_trip(source: CampaignState) -> CampaignState:
	var text := JSON.stringify(source.to_dict())
	var loaded := CampaignState.new()
	var error := loaded.restore(JSON.parse_string(text))
	check(error.is_empty(), "Round-trip: " + error)
	return loaded

func cantina_visits() -> void:
	var house := preload("res://scripts/cantina_house.gd")
	var pilot := fresh()
	var v := pilot.voyage
	v.system_id = Atlas.HOME + 1
	v.visited.append(v.system_id)
	v.hints.erase(v.system_id)
	check(v.visit(pilot, 0).is_empty(), "A rescue dock seats the regulars")
	var draw := v.cantina_draw
	check(round_trip(pilot).voyage.cantina_draw == draw, "Reloading does not reroll the visit")
	var legacy := pilot.to_dict()
	legacy.voyage.erase("cantina_draw")
	var restored := CampaignState.new()
	check(restored.restore(legacy).is_empty() and restored.voyage.cantina_draw == 0, "Pre-seating saves retain the local crew")
	for sector in SectorCatalog.AVAILABLE:
		var lineups := {}
		for choice in 120:
			var bar := house.new(sector, choice)
			var seats := PackedStringArray()
			for role: int in bar.seating:
				seats.append(bar.names[role])
			lineups["|".join(seats)] = true
		check(lineups.size() == 120, "Exactly four out of five with all seating orders: " + sector)
	var astra := house.new("", 19)
	check(astra.names[0] == "Mara Dun" and astra.names == house.new("").names, "Astra's approved crew stays fixed across seating draws")

func chart() -> void:
	var names := {}
	var planets := 0
	var binaries := 0
	var ports := 0
	var belts := 0
	var tiers := [0, 0, 0, 0]
	var types := {}
	var terrain := {}
	var factions := {}
	var sieges := 0
	for id in Atlas.COUNT:
		var label := Atlas.name_for(id)
		if Atlas.RESCUES.has(id):
			check(label == Atlas.planet(id, 0).name, "Rescue system carries its mission name")
		check(not names.has(label), "Star names remain unique: " + label)
		names[label] = true
		var tier := Atlas.tier_between(HOME, id)
		tiers[tier] += 1
		for axis in [1, Atlas.WIDTH, Atlas.PLANE]:
			var neighbor: int = id + axis
			if neighbor >= Atlas.COUNT or (Atlas.cell(neighbor) - Atlas.cell(id)).length_squared() != 1:
				continue
			var needed := Atlas.tier_between(id, neighbor)
			var d := Atlas.distance(id, neighbor)
			check(d <= Atlas.RANGES[needed] and (needed == 0 or d > Atlas.RANGES[needed - 1]), "Every neighboring cell is accessible at its design tier")
		binaries += int(Atlas.binary(id))
		ports += int(Atlas.has_pub(id))
		belts += int(Atlas.has_belt(id))
		sieges += int(Atlas.siege(id))
		factions[Atlas.faction(id)] = true
		check(Voyage.producer(id) != Voyage.consumer(id), "Producer and demand differ")
		for p in Atlas.planet_count(id):
			var planet := Atlas.planet(id, p)
			planets += 1
			types[planet.type] = true
			if planet.landable:
				terrain[planet.biome] = true
			check(planet == Atlas.planet(id, p), "Revisiting a planet is deterministic")
	check(tiers == [100, 384, 672, 2940], "Each drive unlocks a new region")
	check(planets > 10000 and binaries > 30 and binaries < 200 and ports > 1000 and belts > 1000 and sieges > 100, "World diversity")
	check(factions.size() == 5 and types.size() == 8 and terrain.size() == 6, "All governments and biomes exist")
	for id: int in Atlas.RESCUES:
		var need := Atlas.tier_between(HOME, id)
		for drive in 4:
			var here := HOME
			for _hop in 64:
				here = Atlas.next_hop(here, id, Atlas.RANGES[drive])
				if here in [-1, id]:
					break
			check(here == (id if drive >= need else -1), "Distress route tier for " + Atlas.name_for(id))
	print("GALAXY: %d stars, %d planets, %d binaries, %d pubs, %d belts, %d sieges" % [names.size(), planets, binaries, ports, belts, sieges])

func detours() -> void:
	var v := fresh().voyage
	var start := 463
	var goal := 560
	check(Atlas.next_hop(496, 528, v.jump_range(), v.board.has_permit) == -1, "A direct hop cannot bypass a military permit")
	var path := {}
	while start >= 0 and start != goal and not path.has(start):
		path[start] = true
		var hop := Atlas.next_hop(start, goal, v.jump_range(), v.board.has_permit)
		check(hop >= 0 and v.board.has_permit(hop) and Atlas.distance(start, hop) <= v.jump_range(), "A detour respects range and permits")
		start = hop
	check(start == goal, "Allow detours around military bases without routing in circles")
	v.system_id = 495
	v.waypoint = 1489
	check(v.recommend() == 1488, "The plotter cannot see a hidden danger")
	v.encounters["1488"] = "Siege" + Voyage.LOST_APPROACH
	var via := v.recommend()
	check(via >= 0 and via != 1488 and Atlas.distance(via, 1489) <= v.jump_range(), "A second attempt uses the pilot's own knowledge")
	check(v.route_to(1488) == 1488, "A pilot can explicitly return to a previous loss")

func mission_route() -> void:
	var pilot := fresh()
	var v := pilot.voyage
	var detour := HOME + 1
	var goal := HOME - 1
	check(v.mission_system() == -1 and v.mission_hop() == -1 and v.recommend() == HOME, "No job on the initial chart")
	v.waypoint = detour
	check(Atlas.RESCUES.has(detour) and v.recommend() == detour and v.mission_system() == -1, "A plotted rescue beacon is not a contract")
	check(v.accept(pilot, "delivery") == "" and v.mission_system() == goal, "Accepted Caph delivery is the mission")
	v.waypoint = detour
	pilot = round_trip(pilot)
	v = pilot.voyage
	check(v.route_goal() == detour and v.recommend() == detour and v.mission_hop() == goal, "Manual course and job marker survive independently")
	check(v.jump(pilot, detour) == "" and v.here().story == "ignis", "Visit a rescue system while carrying freight")
	check(v.mission_system() == goal and v.mission_hop() == HOME and v.recommend() == HOME, "After the detour, mark the reachable step toward the delivery")
	var blocked := pilot.copy().voyage
	blocked.system_id = Atlas.SOL
	check(blocked.mission_system() == goal and blocked.mission_hop() == -1, "No false jump suggestion across an impassable rift")
	check(v.jump(pilot, HOME) == "" and v.mission_hop() == goal, "Recompute the next hop after each jump")
	v.waypoint = detour
	v.abandon()
	check(v.mission_hop() == -1 and v.mission_system() == -1 and v.recommend() == detour, "Cancellation leaves an unrelated course intact")

func freight() -> void:
	var state := fresh()
	var v := state.voyage
	check(state.shield_capacity() == 0 and state.shields == 0 and not state.autopilot and not state.tractor, "Bare starter loadout")
	check(v.known(HOME - 1) and not v.briefed(HOME + 2) and not v.known(HOME + 2), "Fog over unknown stars")
	check(not v.jump(state, 0).is_empty() and v.system_id == HOME and v.fuel == 20, "Out-of-range jumps are atomic")
	var starting_cash := state.credits
	var cost := v.quote(HOME, "grain", 4)
	check(v.trade(state, "grain", 4) == "" and state.credits == starting_cash - cost, "Buy four tons")
	var lot := round_trip(state)
	var prices: Array = lot.voyage.cargo_prices.grain
	check(prices.reduce(func(a, b): return a + b) == cost, "Recorded execution prices sum to the actual fill")
	lot.voyage.trade(lot, "grain", -1)
	lot.voyage.jettison("grain", 1)
	check(round_trip(lot).voyage.cargo_prices.grain == prices.slice(2), "Sale and jettison remove the oldest receipts")
	check(v.trade(state, "water", 1) != "" and v.add_cargo("rook", "scrap", 1) == 0 and v.hold_used() == 4, "One shared hold")
	check(v.quote(HOME, "grain", -4) < cost, "No instant resale exploit")
	check(v.jump(state, HOME - 1) == "" and v.fuel == 20 - Atlas.fuel_for(HOME, HOME - 1), "Pay once to jump")
	check(v.trade(state, "grain", -4).is_empty() and state.credits > starting_cash, "Profitable interstellar trade")
	check(v.cargo_prices.is_empty(), "Final sale clears purchase history")
	check(v.add_cargo(state.ship, "scrap", 5) == 4 and v.jettison("scrap", 2) == "" and v.hold_used() == 2, "Jettison part of a load")
	check(v.quote(HOME, "scrap", -1) == 100 and v.quote(HOME - 1, "scrap", -1) > 140, "Normal and industrial scrap bids differ")
	v.fuel = 0
	check(v.jump(state, HOME) != "" and v.refuel(state, 10).is_empty() and v.jump(state, HOME) == "", "Refuel before jumping")
	var loaded := round_trip(state)
	check(loaded.voyage.hold_used() == 2 and loaded.voyage.pressure == v.pressure and loaded.voyage.visited == v.visited, "Market and exploration persist")
	state.escort_hit(true)
	check(v.wanted_here(HOME) and v.wanted_here(HOME - Atlas.WIDTH) and not v.wanted_here(HOME - 1), "Warrants follow jurisdiction")
	check(v.jump(state, HOME - Atlas.WIDTH) == "" and v.threat == "Patrol", "Wanted pilots intercepted")
	v.defeated.append(0)
	var retrieval := round_trip(state)
	check(retrieval.voyage.defeated == [0], "Combat roster persists")
	retrieval.eject()
	check(retrieval.ship == "" and retrieval.voyage.system_id == HOME and retrieval.voyage.cargo.is_empty(), "Ejection cannot skip a blockade")
	check(retrieval.purchase("emergency").is_empty(), "Recover without credit")
	round_trip(retrieval)

func escape_pods() -> void:
	var pilot := fresh()
	var v := pilot.voyage
	var menkar := HOME + Atlas.WIDTH
	var before := pilot.credits
	v.add_cargo(pilot.ship, "capsule", 3)
	check(not v.resolve_pod(pilot, "sell").is_empty() and v.hold_used() == 3, "Astra rejects trafficking without losing a pod")
	check(v.resolve_pod(pilot, "release").is_empty() and v.hold_used() == 2 and pilot.credits == before and not v.wanted, "Clinic takes one survivor without payment or charges")
	check(v.jump(pilot, menkar).is_empty() and not v.resolve_pod(pilot, "sell").is_empty(), "Cannot sell survivors during an ambush")
	v.finish_run(pilot)
	var price := v.quote(menkar, "slaves", -1)
	check(v.resolve_pod(pilot, "sell").is_empty() and v.hold_used() == 1 and pilot.credits == before + price, "A slaver's bid consumes one escape pod")
	check(v.wanted == 2 and v._orders(menkar, "slaves") == -1, "Trafficking changes the local price and leaves a warrant")
	var next := round_trip(pilot)
	var ransom := next.voyage.quote(menkar, "capsule", -1)
	check(next.voyage.trade(next, "capsule", -1).is_empty() and next.credits == before + price + ransom and next.voyage.wanted == 3, "Ransom is a separate sale")
	check(not next.voyage.resolve_pod(next, "sell").is_empty() and next.credits == before + price + ransom, "No repeated payouts")
	round_trip(next)

func contracts() -> void:
	for kind in Jobs.KINDS:
		var state := fresh()
		var v := state.voyage
		check(v.accept(state, kind) == "" and v.contract.kind == kind, "Accept " + kind)
		check(v.accept(state, kind) != "", "Only one job at once")
		if v.contract.is_empty():
			continue
		var pay: int = v.contract.pay
		if kind == "surface":
			var prior := state.to_dict()
			prior.voyage.contract.pay /= 5
			var old := CampaignState.new()
			check(old.restore(prior).is_empty() and round_trip(old).voyage.contract.pay * 5 == pay, "Honor pre-raise field work")
		var target: int = v.contract.target
		var expected := state.credits + pay
		var saved := round_trip(state)
		check(saved.voyage.contract == v.contract, "Preserve terms for " + kind)
		check(saved.voyage.mission_system() == target and saved.voyage.mission_hop() == v.recommend(), "Restore job bearings for " + kind)
		if kind != "surface":
			check(v.mission_orbit() == -1 and v.mission_site() == -1, "System-wide " + kind + " has no planet marker")
		if kind == "delivery":
			check(saved.voyage.jettison("freight", 1) == "" and saved.voyage.contract.is_empty() and not saved.voyage.cargo.has("freight"), "Dumping freight forfeits the job")
		for i in 12:
			if v.system_id == target:
				break
			v.fuel = Voyage.TANK
			var step := v.recommend()
			check(step >= 0 and v.jump(state, step).is_empty(), "Follow contract bearings")
			if v.run == "skirmish":
				if v.system_id == target:
					check(state.credits < expected, "Survive before getting paid")
				v.finish_run(state)
		if kind == "mining":
			check(v.begin_run(state, "mining") == "", "Enter a belt")
			for i in 2:
				v.add_cargo(state.ship, "ore", 1)
				v.mined()
				v.defeated.append(i)
			v.belt_distance = 230
			round_trip(state)
			v.finish_run(state)
		if kind == "surface":
			var different := (int(v.contract.planet) + 1) % Atlas.planet_count(target)
			check(v.visit(state, different) == "" and different != v.contract.planet, "Stop at a neighboring planet")
			check(v.mission_hop() == target and v.mission_orbit() == v.contract.planet and v.mission_site() == v.contract.site and v.surface_target() == -1,
				"Local chart marks the assigned world and site before arrival without enabling the site on a different planet")
			v.visit(state, v.contract.planet)
			check(v.begin_run(state, "surface") == "" and v.surface_target() >= 0, "Enter a surface")
			round_trip(state)
			v.finish_run(state, v.surface_target())
		v.settle(state)
		check(state.credits == expected and v.jobs_done == 1 and v.contract.is_empty() and v.hold_used() == 0, "Settle exactly once for " + kind)
		check(v.hints.has(HOME - Atlas.WIDTH * 2 - 1), "Contract reveals a distress beacon")
		check(v.mission_system() == -1 and v.mission_orbit() == -1 and v.mission_site() == -1 and v.mission_hop() == -1, "No marker after settlement or new distress hint")
		round_trip(state)

func shipyard() -> void:
	var state := fresh()
	var v := state.voyage
	state.credits = 1000000
	state.hull = 31.25
	check(state.purchase("patch") == "" and state.hull == 36.25 and state.spent == 25, "Paid partial repairs")
	check(not state.purchase("drive").is_empty(), "Drive requires equipment")
	for item in ["shield", "autopilot", "drive", "armor", "cooling", "primary", "drive", "armor", "cooling", "primary", "shield", "titan", "drive"]:
		check(state.purchase(item) == "", "Upgrade " + item)
	check(v.drive == 3 and state.autopilot and state.shield_capacity() > 0 and state.spent > 500000, "Long-term late-game fit")
	v.add_cargo("titan", "scrap", 15)
	check(state.switch_hull("rook") != "" and state.ship == "titan", "No switching into an overloaded hold")
	v.jettison("scrap", 15)
	check(state.purchase("cabin") == "" and state.purchase("cabin") == "", "Fit both Titan berths")
	check(state.switch_hull("rook") == "" and state.hull == 86.25, "Switching ships keeps existing hull damage")
	check(v.cabins == 1 and round_trip(state).voyage.stored_cabins == 1, "Excess cabins go into storage")
	check(state.switch_hull("titan") == "" and v.cabins == 2 and v.stored_cabins == 0, "Cabins refit on a larger ship")
	var internal := v.tank_capacity("titan")
	for i in 4:
		check(state.purchase("fuel_pod").is_empty(), "Fit external pod")
	var wallet := state.credits
	check(not state.purchase("fuel_pod").is_empty() and state.credits == wallet, "Reject a fifth pod without billing")
	check(v.refuel(state, internal + 100 - v.fuel).is_empty() and v.refuel(state, 1) != "", "Four pods add exactly 100 fuel capacity")
	var small := round_trip(state)
	check(small.switch_hull("rook") == "" and small.voyage.fuel == 142 and small.voyage.stored_fuel > 0, "Smaller hull stows excess fuel")
	var large := round_trip(small)
	check(large.switch_hull("titan") == "" and large.voyage.fuel == internal + 100 and large.voyage.stored_fuel == 0, "Recover parked fuel once")
	check(state.switch_hull("rook") == "" and state.purchase("repair") == "" and state.hull == state.hull_capacity(), "Paid full repair")
	round_trip(state)
	check(state.depart("kharon") != "", "No mission teleportation")
	check(v.jump(state, HOME + 1) == "" and state.depart("ignis") == "", "Rescue from the distress beacon")
	v.escort_damage = 12
	state.escort_hit(true)
	state.rescue_method = "mold"
	state.dock(true, false, 75.0)
	var loaded := round_trip(state)
	check(loaded.last_result == "escort_lost" and loaded.home_manifest.is_empty() and loaded.cleared_sectors.is_empty(), "A destroyed convoy cannot count as a rescue")
	check(loaded.voyage.wanted_here(HOME + 1) and loaded.hull == 75.0 and loaded.depart("ignis").is_empty() and not loaded.escort_lost(), "Survive an escort loss and retry with fines, warrants and damage intact")
	var prior := loaded.credits
	loaded.rescue_method = "mold"
	loaded.dock(true)
	loaded = round_trip(loaded)
	loaded.dock(true)
	check(loaded.credits == prior + 1000, "A successful rescue pays only once across a reload")
	check(not loaded.has_distress_signal(), "A completed rescue has no active distress signal")
	loaded.cleared_sectors.assign(["cryo", "vespera", "xylo", "thalassa", "kharon"])
	loaded.replays_unlocked = true
	check(loaded.rescue_pay("cryo") == 1000 and loaded.rescue_pay("ignis") == 3000, "Only the missing sixth world has the larger offer")
	check(loaded.depart("ignis").is_empty(), "Launch the final rescue")
	loaded.voyage.escort_damage = 12
	loaded.escort_hit(true)
	var before := loaded.credits
	loaded.dock(true)
	check(loaded.credits == before and loaded.has_distress_signal(), "A lost sixth convoy pays nothing and can be retried")
	check(loaded.depart("ignis").is_empty(), "Retry the final rescue")
	loaded.dock(true)
	loaded.dock(true)
	check(loaded.credits == before + 3000 and loaded.debrief.rescue == 3000, "Docking twice cannot double the final award")

func legacy_rescues() -> void:
	var pilot := fresh()
	for id: int in Atlas.RESCUES:
		pilot.voyage.system_id = id
		pilot.voyage.hints.erase(id)
		pilot.voyage.visited.append(id)
		pilot.voyage.visit(pilot, 0)
		var sector: String = Atlas.RESCUES[id]
		check(pilot.depart(sector).is_empty(), "Reach legacy rescue " + sector)
		# Include the higher payment in lifetime earnings before the tour freezes.
		var fee := 20000 if pilot.cleared_sectors.size() == 5 else 5000
		var before := pilot.credits
		pilot.reward(fee - pilot.rescue_pay(sector))
		pilot.dock(true)
		pilot.debrief.rescue = fee
		pilot = round_trip(pilot)
		check(pilot.credits == before + fee and pilot.debrief.rescue == fee, "Preserve pre-rebalance rescue earnings")

func saves() -> void:
	var state := fresh()
	var path := "user://star-voyage-%d.json" % OS.get_process_id()
	var store := CampaignStore.new(path)
	check(store.save_game(state) == OK and store.load_game() == OK, "Schema 15 writes and loads")
	var old := CampaignState.new().to_dict()
	old.schema = 13
	for field in ["legacy_deflector", "autopilot", "voyage"]:
		old.erase(field)
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(old))
	file.close()
	check(store.load_game() == OK and store.migrated and store.state.voyage.enabled and store.state.shields == 100.0, "Preserve the old flight and equipment")
	check(store.state.drive_requirement().is_empty(), "A working legacy deflector qualifies for the first drive")
	check(store.save_game(store.state) == OK and FileAccess.file_exists(store.migration_backup_path), "Backup before conversion")
	DirAccess.remove_absolute(store.migration_backup_path)
	DirAccess.remove_absolute(path)
	state.voyage.accept(state, "delivery")
	for field in ["fuel", "system_id", "drive", "orbit", "standing", "cargo", "contract", "expedition", "visited"]:
		var bad := state.to_dict()
		bad.voyage[field] = {"cargo": {"scrap": 100}, "contract": {"kind": "bogus"}, "visited": [HOME, HOME]}.get(field, -4)
		check(CampaignState.new().restore(bad) != "", "Reject damaged save: " + field)
	for location in ["-1", "0" + str(HOME * 10), str(HOME * 10 + 3), str(HOME * 10 + 8)]:
		var bad := state.to_dict()
		bad.voyage.surveys[location] = 1
		check(CampaignState.new().restore(bad) != "", "Reject invalid survey address " + location)
	var edited := state.to_dict()
	edited.voyage.contract.pay = 9999999
	check(CampaignState.new().restore(edited) != "", "Reject tampered contract payout")
