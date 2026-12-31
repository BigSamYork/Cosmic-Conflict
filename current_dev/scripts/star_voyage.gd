extends RefCounted
## Player facts only. Star systems, planetary layouts and local offers are
## pure functions of their identifiers, so the save grows with exploration.
const Atlas := preload("res://scripts/star_atlas.gd")
const Board := preload("res://scripts/bulletin_board.gd")
var board := Board.new()
const Sites := preload("res://scripts/planet_sites.gd")
const Work := preload("res://scripts/station_work.gd")
const SHIFTS := Work.JOBS
var work := Work.new()
const Sunday := preload("res://scripts/sunday_route.gd")
var sunday: Sunday
const LOST_APPROACH := " / Hull lost"
const TANK := 42
const INTERNAL_FUEL := {"": TANK, "emergency": TANK, "rook": TANK, "hawk": 60, "titan": 90, "bastion": 120}
const POD_SIZE := 25
const MAX_PODS := 4
const CAPACITY := {"": 0, "emergency": 2, "rook": 4, "hawk": 7, "titan": 18, "bastion": 28}
const GOODS := {
	"grain": ["Grain", 22], "water": ["Ice water", 27], "alloy": ["Titanium", 49],
	"meds": ["Medkits", 61], "chips": ["Processors", 83], "silk": ["Spore silk", 98],
	"relics": ["Banned relics", 130], "ore": ["Iridium ore", 35],
	"machinery": ["Machinery", 90], "liquor": ["Liquor", 45], "narcotics": ["Narcotics", 175],
	"slaves": ["Slaves", 235], "gas": ["Nerve gas", 260], "waste": ["Radioactive waste", 75],
	"firearms": ["Firearms", 148], "capsule": ["Escape pod", 120],
	"scrap": ["Scrap", 100], "freight": ["Sealed freight", 0]
}
const STOCK := ["grain", "water", "alloy", "meds", "chips", "silk", "relics"]
const RESTRICTED := ["relics", "narcotics", "slaves", "gas", "waste", "firearms"]
const MERCHANT_LOOT := ["grain", "alloy", "meds", "capsule"]
const FREIGHTER_EMP_RANGE := 70
const JAIL_SECONDS := 120
var enabled := false
var scanner := false
var scoops := false
var analyzer := false
var camera := false
var cabins := 0
var stored_cabins := 0
var encounter := ""
var callsign := ""
var loot: Array[String] = []
var merchant_disabled := false
var defense_damage := 0
var system_id := Atlas.HOME
var orbit := 0
var fuel := 20
var fuel_pods := 0
var stored_fuel := 0
var chart_view := {}
var drive := 0
var jumps := 0
var cargo: Dictionary = {}
var cargo_prices: Dictionary = {}
var confiscated: Dictionary = {}
var wanted := 0
var warrants: Dictionary = {}
var encounters: Dictionary = {}
var standing: Array[int] = [0, 0, 0, 0]
var escort_damage := 0
var run := ""
var threat := ""
var defeated: Array[int] = []
var belt_distance := 0.0
var flight_systems: Dictionary = {}
var canisters: Dictionary = {}
var expedition: Dictionary = {}
var contract: Dictionary = {}
var jobs_done := 0
var visited: Array[int] = [Atlas.HOME]
var hints: Array[int] = [Atlas.HOME + 1, Atlas.HOME - 1, Atlas.HOME - Atlas.WIDTH]
var waypoint := -1
var message := ""
var parked_damage: Dictionary = {}
var pressure: Dictionary = {}
var shift_count := 0
var shift: Dictionary = {}

func shift_seed() -> int:
	return Atlas.roll(system_id, 303 + shift_count, 10000000)

func station_cast_key() -> int:
	if (system_id == Atlas.HOME and orbit == 0) or not here().story.is_empty():
		return 0
	return system_id * 16 + orbit + 1

static func capacity(ship: String) -> int:
	return CAPACITY.get(ship, 0)

func tank_capacity(ship: String) -> int:
	return INTERNAL_FUEL[ship] + fuel_pods * POD_SIZE

func transfer_fuel(ship: String) -> void:
	var total := fuel + stored_fuel
	fuel = mini(total, tank_capacity(ship))
	stored_fuel = total - fuel

static func cabin_limit(ship: String) -> int:
	return 2 if ship in ["titan", "bastion"] else 1 if ship in ["rook", "hawk"] else 0

func hold_used() -> int:
	var total := int(sunday != null and sunday.jo != null and sunday.jo.kit_bay() and sunday.jo.patient == "Kit")
	for count: int in cargo.values():
		total += count
	return total

func free_hold(ship: String) -> int:
	var reserved := sunday != null and sunday.reserved() and (sunday.jo == null or sunday.jo.patient != "Kit")
	return capacity(ship) - hold_used() - int(reserved)

func sunday_order(pilot, sector: String) -> String:
	if not ready(pilot):
		return "Report to Rill after clearance."
	if sector == "retainer":
		if sunday != null:
			return "Rill already paid the retainer."
		if system_id != Atlas.HOME or orbit != 0:
			return "Meet Rill at Astra Station."
		sunday = Sunday.new()
		pilot.reward(1)
		message = "Rill paid 1 CR. " + sunday.instruction(self)
		return ""
	if sunday == null:
		return "Meet Rill at Astra Station first."
	if sector == "nell":
		return sunday.begin_watch(self)
	if sector == "sol":
		return sunday.begin_freight(self)
	if sector == "jo":
		return sunday.begin_line(self)
	if sunday.jo != null and sector in ["signal", "pod", "guns", "clinic", "watch"]:
		var error := sunday.jo.accept(pilot, sector)
		if not error.is_empty():
			return error
		if sector in ["pod", "guns", "watch"]:
			return pilot.depart(sunday.pin, true)
		return ""
	if sector == "language" and sunday.nell != null:
		sunday.nell.english = not sunday.nell.english
		message = "Contact audio: English." if sunday.nell.english else "Contact audio: local voices with English captions."
		return ""
	return sunday.choose(self, sector, pilot.ship)

func sunday_guidance() -> bool:
	return sunday != null and contract.is_empty() and board.active.is_empty() and sunday.target() >= 0

func add_cargo(ship: String, good: String, quantity: int, prices: Array[int] = []) -> int:
	if not GOODS.has(good) or quantity <= 0:
		return 0
	var accepted := mini(quantity, free_hold(ship))
	if accepted > 0:
		# Keep the execution price of each tonne in loading order. Zero
		# denotes recovered cargo or stock from a save without receipts.
		if not prices.is_empty() or cargo_prices.has(good):
			var lots: Array[int] = []
			if cargo_prices.has(good):
				lots = cargo_prices[good]
			lots.resize(cargo.get(good, 0))
			lots.append_array(prices)
			lots.resize(int(cargo.get(good, 0)) + accepted)
			cargo_prices[good] = lots
		cargo[good] = int(cargo.get(good, 0)) + accepted
	return maxi(0, accepted)

func remove_cargo(good: String, quantity: int, sale := false) -> bool:
	if quantity <= 0 or quantity > int(cargo.get(good, 0)):
		return false
	cargo[good] -= quantity
	if sunday != null:
		sunday.removed(self, good, quantity, sale)
		if sunday.nell != null:
			sunday.nell.removed(self, good, quantity, sale)
	if cargo_prices.has(good):
		var remaining: Array = cargo_prices[good].slice(quantity)
		if remaining.is_empty() or remaining.max() == 0:
			cargo_prices.erase(good)
		else:
			cargo_prices[good] = remaining
	if cargo[good] == 0:
		cargo.erase(good)
	if good == "ore" and contract.get("kind") == "mining":
		contract.mined = mini(contract.mined, cargo.get("ore", 0))
	return true

func change_standing(faction: int, amount: int) -> void:
	if faction == Atlas.NEUTRAL:
		return
	standing[faction] = clampi(standing[faction] + amount, -10, 10)

func reputation(id: int) -> int:
	var flag := Atlas.faction(id)
	return 0 if flag == Atlas.NEUTRAL else standing[flag]

func record_crime(points: int) -> void:
	wanted = mini(9, wanted + points)
	warrants[str(system_id)] = mini(9, int(warrants.get(str(system_id), 0)) + points)

func wanted_here(id: int) -> bool:
	return warrants.has(str(id)) or (Atlas.law(id) == "Police state" and wanted > 0)

func briefed(id: int) -> bool:
	return id in Atlas.BRIEFED or visits.has(str(id))

func mined() -> void:
	if contract.get("kind") == "mining" and contract.target == system_id:
		contract.mined = mini(contract.quantity, int(contract.mined) + 1)

func jump_range() -> float:
	return Atlas.RANGES[drive]

func here() -> Dictionary:
	return Atlas.planet(system_id, orbit)

func known(id: int) -> bool:
	return id in visited or id in hints

func reveal(id: int) -> void:
	if not known(id):
		hints.append(id)

func mission_system() -> int:
	# The board directs an untraced hit and a returning officer to the
	# issuing port. Its raw posting target would reveal a hidden contact.
	if sunday_guidance():
		return sunday.target()
	return board.target() if not board.active.is_empty() else contract.get("target", -1)

func mission_hop() -> int:
	return route_to(mission_system())

func _local_surface_job() -> Dictionary:
	if mission_system() != system_id or board.returning:
		return {}
	var job := board.active if not board.active.is_empty() else contract
	# System-wide postings also carry a default planet number of zero.
	return job if job.get("site", -1) >= 0 else {}

func mission_orbit() -> int:
	if sunday_guidance() and sunday.target() == system_id:
		return 0
	return _local_surface_job().get("planet", -1)

func mission_site() -> int:
	return _local_surface_job().get("site", -1)

func surface_target() -> int:
	var job := _local_surface_job()
	return job.site if job.get("planet", -1) == orbit else -1

func route_goal() -> int:
	return waypoint if waypoint >= 0 else mission_system()

func recommend() -> int:
	var target := route_goal()
	return system_id if target < 0 else route_to(target)

func route_to(target: int) -> int:
	if target < 0 or target == system_id:
		return target
	# Plot from the pilot's log. Never consult unrevealed system hazards.
	# A pilot can still explicitly select a previous loss for another try.
	return Atlas.next_hop(system_id, target, jump_range(), _can_route.bind(target))

func _can_route(id: int, target: int) -> bool:
	if sunday != null and sunday.sol != null and not sunday.sol.allows(self, id):
		return false
	return board.has_permit(id) and (id == target or not encounters.get(str(id), "").ends_with(LOST_APPROACH))

func authorized() -> bool:
	return scanner or (board.remaining() > 0 and board.requested_encounter(system_id) == "fugitive")

func intercept(pilot, kind: String) -> String:
	if sunday != null and sunday.locked():
		return "Finish Jo's distress call before intercepting another ship."
	if not ready(pilot):
		return "No available ship."
	var job := board.requested_encounter(system_id)
	if kind not in ["trader", "fugitive"] and (kind != job or job.is_empty()):
		return "No matching contact in this system."
	encounter = kind
	callsign = board.active.contact if kind == job else Board.name_for(system_id, board.traffic)
	board.traffic += 1
	defense_damage = 0
	if kind == "trader":
		loot.assign(MERCHANT_LOOT)
	threat = {"fugitive": "Fugitive", "assassin": "Escort wing", "trader": "Freighter", "patrol": "Raiders", "defense": "Raiders"}[kind]
	return begin_run(pilot, "skirmish")

func disable_merchant() -> bool:
	if run != "skirmish" or encounter != "trader" or not defeated.is_empty():
		return false
	# The intact ship is out of the fight. Its crew keeps the escape pod.
	merchant_disabled = true
	defeated.append(0)
	loot.erase("capsule")
	return true

func _resolve_intercept(pilot) -> void:
	var charge := ""
	if encounter == "trader" and merchant_disabled:
		charge = "Piracy"
	elif encounter in ["trader", "assassin"] or (encounter == "fugitive" and not authorized()):
		charge = "Murder"
	if not charge.is_empty():
		var penalty := 1 if merchant_disabled else 3
		record_crime(penalty)
		change_standing(Atlas.faction(system_id), -penalty)
		message = ""
	elif encounter == "fugitive" and board.requested_encounter(system_id) != "fugitive":
		var bounty := 35 + Atlas.roll(system_id, 850 + board.traffic, 45)
		pilot.reward(bounty)
		message = "Warrant confirmed. %d CR bounty for %s." % [bounty, callsign]
	board.settle(pilot, encounter)
	if not charge.is_empty():
		message = ("%s charge filed in %s. Warrant issued. " % [charge, Atlas.name_for(system_id)] + message).strip_edges()
	encounter = ""
	callsign = ""
	merchant_disabled = false
	defense_damage = 0
	loot.clear()

func danger(id: int) -> String:
	if Atlas.siege(id):
		return "Siege"
	var law := Atlas.law(id)
	# A warrant can't displace a hostile navy in its own territory.
	if law != "Pirates" and (board.friction(id) or (law == "Faction patrol" and reputation(id) <= -3)):
		return "Blockade"
	if wanted_here(id) or (law == "Police state" and contract.get("kind") == "smuggling"):
		return "Patrol"
	if law == "Pirates":
		return "Pirates"
	if contract.get("target") == id and contract.kind == "smuggling":
		return "Interceptors"
	if board.active.get("hunted", false) and board.remaining() > 0 and board.target() == id:
		return "Interceptors"
	return ""

func pursuit_force() -> PursuitWing:
	if threat == "Siege":
		return PursuitWing.new(PursuitWing.Force.SIEGE)
	if threat == "Blockade":
		return PursuitWing.new(PursuitWing.Force.NAVY)
	if threat == "Patrol" and wanted_here(system_id):
		return PursuitWing.new(PursuitWing.Force.TACTICAL if wanted >= 3 else PursuitWing.Force.POLICE)
	return null

func waves() -> int:
	if encounter in ["trader", "fugitive", "assassin"]:
		return 1
	if encounter in ["patrol", "defense"]:
		return 2
	var pursuit := pursuit_force()
	if pursuit != null:
		return pursuit.waves
	return 2 if threat == "Interceptors" or (threat == "Patrol" and wanted >= 3) else 1

func permit_error(id: int) -> String:
	if id < 0 or id >= Atlas.COUNT or board.has_permit(id):
		return ""
	if not known(id):
		return "Transit permit required."
	return "Transit requires the rank of %s in %s." % [Board.RANKS[Board.permit_rank(id)], Atlas.FACTIONS[Atlas.faction(id)]]

func jump_error(pilot, id: int) -> String:
	if sunday != null and sunday.locked():
		return "Finish Jo's distress call at this port before jumping."
	if not ready(pilot):
		return "Dock with an active ship before plotting a jump."
	if id < 0 or id >= Atlas.COUNT or id == system_id:
		return "Select another system."
	if not board.has_permit(id):
		return permit_error(id)
	if Atlas.distance(system_id, id) > jump_range():
		return "Beyond drive range. Follow the plotted hops or upgrade your drive."
	if fuel < Atlas.fuel_for(system_id, id):
		return "Buy more hyperspace fuel under Trade or Ship."
	if sunday != null and sunday.sol != null and not sunday.sol.allows(self, id):
		return "Sol requires legal freight at every stop. Reroute or release the account before jumping."
	return ""

func ready(pilot) -> bool:
	return enabled and work.registered and pilot.phase == "market" and not pilot.ship.is_empty() and pilot.tour_result.is_empty() and run.is_empty()

func can_work(pilot, kind: String) -> bool:
	if sunday != null and sunday.locked():
		return false
	return enabled and pilot.phase == "market" and (not work.registered or not pilot.ship.is_empty()) \
		and pilot.tour_result.is_empty() and (run.is_empty() or run == kind) and work.unlocked(kind)

var departure := Atlas.HOME * 10
var visits: Dictionary = {}
var cantina_draw := 0

func seat_cantina() -> void:
	if orbit != 0 or not Atlas.RESCUES.has(system_id):
		cantina_draw = 0
		return
	# One of 24 seat permutations and one of five absentees.
	# A private draw never advances the encounter or trade random stream.
	var rng := RandomNumberGenerator.new()
	rng.randomize()
	cantina_draw = rng.randi_range(0, 119)

func visit(pilot, index: int) -> String:
	if sunday != null and sunday.locked():
		return "Finish the Sunday Line transfer before changing ports."
	if not ready(pilot) or index < 0 or index >= Atlas.planet_count(system_id):
		return "Orbital transfer unavailable."
	orbit = index
	seat_cantina()
	visits[str(system_id)] = int(visits.get(str(system_id), 0)) | (1 << orbit)
	message = "Docked at %s." % here().port
	settle(pilot)
	board.settle(pilot)
	return ""

func jump(pilot, id: int) -> String:
	var error := jump_error(pilot, id)
	if not error.is_empty():
		return error
	var units := Atlas.fuel_for(system_id, id)
	if sunday != null and sunday.sol != null:
		sunday.sol.record_jump(self, units)
	fuel -= units
	board.elapsed += ceilf(30.0 + 8.0 * Atlas.distance(system_id, id))
	# Settle deadlines on docking, after any inspection or encounter, so
	# arrival text cannot erase a failed contract notice.
	departure = system_id * 10 + orbit
	jumps += 1
	# Old orders are absorbed by the market and no longer occupy the save.
	for key in pressure.keys():
		if jumps - pressure[key].at >= 6:
			pressure.erase(key)
	system_id = id
	chart_view.clear()
	orbit = 0
	if not visited.has(id):
		visited.append(id)
	hints.erase(id)
	if waypoint == id:
		waypoint = -1
	if needs_clearance():
		run = "customs"
		return ""
	_arrival(pilot)
	return ""

func _arrival(pilot, force_patrol := false) -> void:
	var id := system_id
	threat = danger(id)
	if force_patrol and threat not in ["Siege", "Blockade"]:
		threat = "Patrol"
	if not threat.is_empty():
		encounters[str(id)] = threat
		begin_run(pilot, "skirmish")
		message = "%s on approach. Destroy every hostile to dock." % threat
	else:
		visit(pilot, 0)

func begin_run(pilot, kind: String) -> String:
	if sunday != null and sunday.locked():
		return "The Sunday Line crew is waiting here."
	if not ready(pilot):
		return "Launch requires a docked ship."
	if kind == "mining":
		if not Atlas.has_belt(system_id):
			return "No mineable belt here."
		pilot.phase = "asteroids"
	elif kind == "skirmish" and not threat.is_empty():
		pilot.phase = "orbit"
	elif kind == "surface" and here().landable:
		expedition.clear()
	else:
		return "That destination is unavailable."
	run = kind
	reset_encounter()
	pilot.break_combo()
	pilot.rescue_method = ""
	pilot.vespera_boarding = ""
	if kind != "surface":
		# Non-story encounters borrow a regional flight style, never a
		# completed rescue or its story-specific boarding and convoy events.
		var style := ["ignis", "cryo", "vespera", "thalassa", "kharon"]
		pilot.sector = style[Atlas.roll(system_id, 77, style.size())]
	pilot.sortie_id += 1
	pilot.sortie_start_shots = pilot.stats.shots
	pilot.sortie_start_hits = pilot.stats.hits
	pilot.last_result = "departed"
	return ""

func reset_encounter() -> void:
	defeated.clear()
	belt_distance = 0.0
	flight_systems.clear()
	canisters.clear()

func finish_run(pilot, site := -1) -> void:
	if run in ["customs", "jail"]:
		return # Only a customs decision can clear an outstanding inspection.
	var previous := run
	run = ""
	reset_encounter()
	pilot.phase = "market"
	pilot.settled_sortie_id = pilot.sortie_id
	pilot.shields = pilot.shield_capacity()
	pilot.break_combo()
	pilot.last_result = "new"
	expedition.clear()
	if previous != "skirmish" or not encounter.is_empty():
		seat_cantina()
	if previous == "skirmish":
		if not encounter.is_empty():
			threat = ""
			_resolve_intercept(pilot)
			return
		if threat == "Pirates":
			change_standing(Atlas.faction(system_id), 1)
		elif threat == "Patrol" or threat == "Blockade":
			record_crime(1)
			change_standing(Atlas.faction(system_id), -2)
		threat = ""
		visit(pilot, 0)
	else:
		message = "Back at %s. %d / %d t in the hold." % [here().port, hold_used(), capacity(pilot.ship)]
		settle(pilot, site)
		board.settle(pilot, "", site)

func leave_encounter() -> void:
	reset_encounter()
	confiscated.clear()
	run = ""
	threat = ""
	encounter = ""
	callsign = ""
	merchant_disabled = false
	defense_damage = 0
	escort_damage = 0
	loot.clear()
	shift.clear()
	expedition.clear()

func lost_ship() -> void:
	if run == "skirmish" and encounter.is_empty():
		encounters[str(system_id)] = threat + LOST_APPROACH
		# Losing the fight cannot bypass an arrival blockade.
		system_id = departure / 10
		orbit = departure % 10
	leave_encounter()
	scanner = false
	camera = false
	scoops = false
	analyzer = false
	cabins = 0
	fuel_pods = 0
	fuel = mini(fuel, TANK)
	board.cancel(self, "Ship lost.")
	# The station retains the drive license. Losing a hull beyond a rift
	# must not strand the replacement skiff on the wrong side.
	if cargo.has("freight"):
		abandon()
	elif not contract.is_empty():
		contract.mined = 0
	cargo.clear()
	cargo_prices.clear()
	if sunday != null:
		sunday.clear_lot()
		sunday.flying = false
		if sunday.jo != null:
			sunday.jo.lost(sunday)
		else:
			sunday.pin = ""
		if sunday.nell != null:
			sunday.nell.lost()
	message = "Recovered at %s. Active hull, fittings and cargo lost." % here().port

static func producer(id: int) -> String:
	if id == Atlas.HOME:
		return "grain"
	if id == Atlas.HOME - 1:
		return "alloy"
	match Atlas.economy(id):
		"Agricultural": return "grain" if Atlas.roll(id, 80, 2) else "liquor"
		"Industrial": return "machinery"
		"Refinery": return "alloy"
		"Extraction": return "water"
		"Commercial": return "silk"
		"Naval": return "firearms"
	return "chips" if Atlas.roll(id, 80, 2) else "meds"

static func consumer(id: int) -> String:
	if id == Atlas.HOME:
		return "alloy"
	if id == Atlas.HOME - 1:
		return "grain"
	match Atlas.economy(id):
		"Industrial": return "grain" if Atlas.roll(id, 81, 2) else "liquor"
		"Agricultural", "Extraction": return "machinery"
		"Naval": return "chips"
	var demand: String = STOCK[Atlas.roll(id, 81, STOCK.size())]
	return demand if demand != producer(id) else "grain"

static func banned(id: int, good: String) -> bool:
	if good not in RESTRICTED:
		return false
	if Atlas.law(id) == "Pirates":
		return false
	if Atlas.law(id) == "Police state":
		return true
	if good in ["slaves", "gas"]:
		return Atlas.faction(id) != 2
	if good in ["relics", "narcotics"]:
		return Atlas.faction(id) in [0, 1]
	if good == "waste":
		return Atlas.economy(id) not in ["Refinery", "Extraction"]
	return Atlas.law(id) != "Military" and Atlas.faction(id) not in [1, 2]

func needs_clearance() -> bool:
	for good in cargo:
		if banned(system_id, good):
			return true
	return false

func bribe_cost() -> int:
	var units := 0
	for good in cargo:
		if banned(system_id, good):
			units += int(cargo[good])
	return 28 + units * (12 if Atlas.law(system_id) == "Police state" else 6)

func _custody_receipt() -> String:
	var items := PackedStringArray()
	for good in RESTRICTED:
		if confiscated.has(good):
			items.append("%d t of %s" % [confiscated[good], GOODS[good][0]])
	var manifest := ", ".join(items)
	if items.size() > 1:
		manifest = ", ".join(items.slice(0, items.size() - 1)) + " and " + items[-1]
	return "Customs seized %s. %d s added to station time." % [manifest, JAIL_SECONDS]

func customs(pilot, decision: String) -> String:
	if pilot.phase != "market":
		return "No pending inspection."
	if run == "jail" and decision == "release":
		confiscated.clear()
	elif run != "customs" or decision not in ["surrender", "bribe", "run", "evaded", "caught"] or not needs_clearance():
		return "No pending inspection."
	elif decision == "bribe":
		var cost := bribe_cost()
		if cost > pilot.credits:
			return "You cannot cover the bribe."
		pilot.credits -= cost
		pilot.spent += cost
	elif decision in ["surrender", "caught"]:
		for good in cargo.keys():
			if banned(system_id, good):
				if decision == "caught":
					confiscated[good] = cargo[good]
				remove_cargo(good, cargo[good])
		if decision == "caught":
			# The jail checkpoint includes the entire sentence. Reloading it
			# never charges time again or settles a posting before docking.
			run = "jail"
			board.elapsed += JAIL_SECONDS
			message = _custody_receipt()
			return ""
	run = ""
	_arrival(pilot, decision == "run")
	return ""

static func fuel_price(id: int) -> int:
	return 2 if id == Atlas.HOME else 2 + Atlas.roll(id, 82, 3)

func _market_key(id: int, good: String) -> String:
	# Chart comparisons use the arrival port. Outlying scrap yards keep
	# separate books even when two planets share the same economy.
	if good == "scrap" and id == system_id and orbit > 0:
		return "%d/scrap/%d" % [id, orbit]
	return "%d/%s" % [id, good]

func _orders(id: int, good: String) -> int:
	var entry: Dictionary = pressure.get(_market_key(id, good), {})
	if entry.is_empty():
		return 0
	return int(move_toward(entry.count, 0, 2 * (jumps - entry.at)))

## Positive quantity buys from the port. Quote each successive unit at the
## new depth, so splitting a large order never changes its execution price.
func quote(id: int, good: String, quantity: int, prices: Array[int] = []) -> int:
	if good == "freight" or not GOODS.has(good) or quantity == 0 or absi(quantity) > 28:
		return 0
	if quantity > 0 and (good in ["ore", "capsule"] or banned(id, good)):
		return 0
	var base: int = GOODS[good][1]
	var local := 94 + Atlas.roll(id, 90 + GOODS.keys().find(good), 13)
	var high_tech := good in ["chips", "meds", "machinery", "firearms"]
	local += (6 - Atlas.tech(id)) * (2 if high_tech else -1)
	match Atlas.climate(id):
		"Boom": local += 8
		"Recession": local -= 9
		"Famine": local += 48 if good in ["grain", "water", "meds"] else -4
		"Embargo": local += 30 if high_tech else 0
		"Shortage": local += 28 if good == consumer(id) else 3
	if banned(id, good):
		local += 54
	elif good in RESTRICTED and Atlas.law(id) == "Pirates":
		local -= 18
	if good == producer(id):
		local -= 34
	elif good == consumer(id):
		local += 154 if Atlas.siege(id) else 43
	elif good == "scrap":
		# The neutral first bid is 100 CR after the normal eight-point spread.
		var yard := orbit if id == system_id else 0
		local = 108 + int({"Extraction": -57, "Refinery": -32, "Industrial": 57,
			"Research": 22, "Naval": 85}.get(Atlas.economy(id), 0))
		local += int({"Boom": 30, "Recession": -22, "Famine": -12,
			"Embargo": 48, "Shortage": 66}.get(Atlas.climate(id), 0))
		if yard > 0:
			# Orbital transfers are free. Keep the local variation inside
			# the tightest return spread, even for a well-known trader.
			local += (1 + Atlas.roll(id, 990 + yard, 3)) * (1 if yard % 2 else -1)
		local = maxi(34, local)
	elif good == "ore":
		local = 62 + Atlas.roll(id, 99, 55)
	elif good == "capsule":
		local = 120 if Atlas.law(id) == "Pirates" else 75
	var spread := 8 - clampi(reputation(id), -5, 4)
	var depth := _orders(id, good)
	var cost := 0
	var direction := signi(quantity)
	for i in absi(quantity):
		var shift := clampi(depth + direction * i, -12, 12)
		var unit_price := maxi(1, roundi(base * (local + shift + direction * spread) / 100.0))
		if quantity > 0:
			prices.append(unit_price)
		cost += unit_price
	return cost

func trade(pilot, good: String, quantity: int) -> String:
	if not ready(pilot):
		return "Trading requires a docked ship."
	var prices: Array[int] = []
	var cost := quote(system_id, good, quantity, prices)
	if cost <= 0:
		return "This item cannot be traded here."
	var delivery := sunday != null and quantity < 0 and sunday.qualifies(self, good, -quantity)
	if quantity > 0:
		if cost > pilot.credits:
			return "Not enough credits for this order."
		if quantity > free_hold(pilot.ship):
			if sunday != null and sunday.reserved():
				return "Rill needs one empty tonne. Release the kitchen under Jobs > Sunday Pay to use it."
			return "Insufficient hold space."
		add_cargo(pilot.ship, good, quantity, prices)
		if sunday != null:
			sunday.bought(self, good, int(cargo[good]) - quantity)
		pilot.credits -= cost
		pilot.spent += cost
	elif remove_cargo(good, -quantity, true):
		pilot.reward(cost)
		if good == "ore":
			pilot.mineral_credits += cost
		if good == "capsule" or banned(system_id, good):
			record_crime(1)
	else:
		return "Not enough cargo in the hold."
	_record_order(good, quantity)
	message = "%s %d t of %s for %d CR." % ["Bought" if quantity > 0 else "Sold", absi(quantity), GOODS[good][0], cost]
	if delivery:
		message += " " + sunday.sign_sale(self, good)
	if good == "capsule":
		message = "Collected %d CR in ransom. Warrant issued." % cost
	return ""

func _record_order(good: String, quantity: int) -> void:
	pressure[_market_key(system_id, good)] = {"at": jumps, "count": clampi(_orders(system_id, good) + quantity, -12, 12)}

func resolve_pod(pilot, action: String) -> String:
	if not ready(pilot) or action not in ["release", "sell"]:
		return "Dock to transfer a survivor."
	if action == "sell" and banned(system_id, "slaves"):
		return "There is no slave market at this port."
	if not remove_cargo("capsule", 1):
		return "No escape pod in the hold."
	if action == "release":
		message = "Survivor transferred to the station clinic."
		return ""
	var price := quote(system_id, "slaves", -1)
	_record_order("slaves", -1)
	pilot.reward(price)
	record_crime(2)
	change_standing(Atlas.faction(system_id), -2)
	message = "Sold a captive for %d CR. Trafficking warrant issued." % price
	return ""

func refuel(pilot, units: int) -> String:
	if not ready(pilot) or units < 1 or fuel + units > tank_capacity(pilot.ship):
		return "Check the fuel tank before ordering."
	var cost := fuel_price(system_id) * units
	if cost > pilot.credits:
		return "Not enough credits. The cantina hires kitchen hands."
	fuel += units
	if sunday != null and sunday.sol != null and not sunday.sol.lot.is_empty():
		sunday.sol.lot.pump += cost
	pilot.credits -= cost
	pilot.spent += cost
	message = "Loaded %d %s of hyperspace fuel for %d CR." % [units, "unit" if units == 1 else "units", cost]
	return ""

const Jobs := preload("res://scripts/cantina_jobs.gd")

func accept(pilot, kind: String) -> String:
	if not ready(pilot) or not contract.is_empty() or not board.active.is_empty():
		return "Finish or abandon the current contract first."
	var job := Jobs.offer(system_id, jobs_done, kind)
	if job.is_empty():
		return "No such offer at this port."
	if job.kind in ["delivery", "smuggling"]:
		if job.quantity > free_hold(pilot.ship):
			return "Make room for %d t of sealed freight." % job.quantity
		add_cargo(pilot.ship, "freight", job.quantity)
	contract = job
	reveal(job.target)
	waypoint = job.target if job.target != system_id else -1
	message = Jobs.instructions(job)
	return ""

func abandon() -> void:
	if contract.is_empty():
		return
	change_standing(Atlas.faction(contract.source), -1)
	if waypoint == contract.target:
		waypoint = -1
	contract = {}
	cargo.erase("freight")
	message = "Contract cancelled. Standing with the client faction fell by one."

func jettison(good: String, quantity: int) -> String:
	if good == "freight" and cargo.has(good):
		if board.active.is_empty():
			abandon()
		else:
			board.cancel(self, "Freight jettisoned.")
	elif remove_cargo(good, quantity):
		message = "Jettisoned %d t of %s." % [quantity, GOODS[good][0]]
	else:
		return "Cargo unavailable."
	return ""

func settle(pilot, site := -1) -> void:
	if contract.is_empty() or system_id != contract.target or pilot.phase != "market" or not run.is_empty():
		return
	match contract.kind:
		"delivery", "smuggling":
			if not remove_cargo("freight", contract.quantity):
				return
			if contract.kind == "smuggling":
				record_crime(1)
		"mining":
			if contract.mined < contract.quantity or not remove_cargo("ore", contract.quantity):
				return
		"surface":
			if site < 0 or site != surface_target():
				return
	var pay: int = contract.pay
	pilot.reward(pay)
	jobs_done += 1
	change_standing(Atlas.faction(contract.source), 1)
	contract = {}
	var clue := intel(pilot)
	message = "Contract complete. Earned %d CR. %s" % [pay, clue]

func intel(pilot) -> String:
	for id: int in Atlas.RESCUES:
		if not known(id) and not pilot.cleared_sectors.has(Atlas.RESCUES[id]):
			reveal(id)
			return "Distress coordinates for %s added to the chart." % Atlas.name_for(id)
	for radius in [12.0, 26.0, 60.0]:
		for id in Atlas.nearby(system_id, radius):
			if not known(id) and (Atlas.binary(id) or Atlas.has_pub(id)):
				reveal(id)
				return "New chart data for %s." % Atlas.name_for(id)
	return "No new beacons in range."

# Only sparse, player-altered records go into JSON. Catalogs, meshes, markets
# without recent trades and unvisited planets are reconstructed on demand.
var surveys: Dictionary = {}
const LIMITS := {
	"system_id": Atlas.COUNT - 1, "orbit": 8, "drive": 3,
	"jumps": 1000000000, "wanted": 9, "escort_damage": 12, "jobs_done": 1000000000,
	"departure": Atlas.COUNT * 10 - 1, "shift_count": 1000000000, "defense_damage": 100, "cabins": 2, "stored_cabins": 2
}
const FLAGS := ["scanner", "scoops", "analyzer", "camera"]
const RECORDS := ["cargo", "expedition", "contract", "parked_damage", "pressure", "visits", "surveys", "warrants", "encounters"]
const LISTS := ["standing", "defeated", "visited", "hints"]

func to_dict() -> Dictionary:
	if not enabled:
		return {}
	# Older builds require the field. Never arm the retired automatic
	# siege hit, even if this checkpoint originally had one pending.
	var data := {"run": run, "threat": threat, "shock": false, "belt_distance": belt_distance,
		"fuel": fuel, "fuel_pods": fuel_pods, "stored_fuel": stored_fuel, "cargo_prices": cargo_prices.duplicate(true),
		"waypoint": waypoint, "message": message, "board": board.to_dict(), "encounter": encounter,
		"callsign": callsign, "loot": loot.duplicate(), "shift": shift.duplicate(true), "work": work.to_dict()}
	for key in LIMITS.keys() + FLAGS:
		data[key] = get(key)
	for key in RECORDS + LISTS:
		data[key] = get(key).duplicate(true)
	if not confiscated.is_empty():
		data.confiscated = confiscated.duplicate()
	if sunday != null:
		data.sunday = sunday.to_dict()
	if chart_view.get("port") == system_id * 10 + orbit:
		var center: Vector3 = chart_view.center
		data.chart_view = [center.x, center.y, center.z, chart_view.yaw, chart_view.tilt, chart_view.extent]
	if not flight_systems.is_empty():
		data.flight_systems = flight_systems.duplicate()
	if not canisters.is_empty():
		data.canisters = canisters.duplicate(true)
	if merchant_disabled:
		data.merchant_disabled = true
	if cantina_draw != 0:
		data.cantina_draw = cantina_draw
	return data

static func _number(value: Variant, maximum: float) -> bool:
	return (value is int or value is float) and is_finite(value) and value >= 0 and value <= maximum

static func _whole(value: Variant, maximum: int, minimum := 0) -> bool:
	return (value is int or value is float) and is_finite(value) and value >= minimum and value <= maximum and floorf(value) == value

static func _address(key: Variant) -> bool:
	return key is String and key.is_valid_int() and int(key) >= 0 and key == str(int(key))

static func _unique_ids(data: Array, limit: int, into: Array[int]) -> bool:
	var seen := {}
	if data.size() > limit:
		return false
	for id in data:
		if not _whole(id, limit - 1) or seen.has(int(id)):
			return false
		seen[int(id)] = true
	into.assign(data)
	return true

func restore(data: Variant, pilot) -> String:
	if not data is Dictionary:
		return "Missing flight log."
	if data.is_empty():
		if pilot.ship.is_empty() and pilot.stats.ejections == 0:
			return "Missing station work record."
		return ""
	enabled = true
	if not _whole(data.get("cantina_draw", 0), 119):
		return "Invalid cantina seating."
	cantina_draw = int(data.get("cantina_draw", 0))
	if not _whole(data.get("fuel_pods", 0), 0 if pilot.ship.is_empty() else MAX_PODS):
		return "Invalid external fuel pods."
	fuel_pods = int(data.get("fuel_pods", 0))
	if not _whole(data.get("fuel"), tank_capacity(pilot.ship)) or not _whole(data.get("stored_fuel", 0), INTERNAL_FUEL.bastion - INTERNAL_FUEL[pilot.ship]):
		return "Invalid fuel reserve."
	fuel = int(data.fuel)
	stored_fuel = int(data.get("stored_fuel", 0))
	for key in FLAGS:
		if not data.get(key) is bool or (data[key] and pilot.ship.is_empty()):
			return "Invalid ship fitting."
		set(key, data[key])
	for key in LIMITS:
		if not _whole(data.get(key), LIMITS[key]):
			return "Invalid voyage field " + key
		set(key, int(data[key]))
	for key in RECORDS:
		if not data.get(key) is Dictionary:
			return "Invalid voyage record " + key
	for key in LISTS:
		if not data.get(key) is Array:
			return "Invalid voyage list " + key
	if not _whole(data.get("waypoint"), Atlas.COUNT - 1, -1) or not data.get("message") is String or data.message.length() > 512:
		return "Invalid star chart log."
	waypoint = int(data.waypoint)
	message = data.message
	if data.has("chart_view"):
		var view: Variant = data.chart_view
		if not view is Array or view.size() != 6:
			return "Invalid chart view."
		for value in view:
			if not (value is int or value is float) or not is_finite(value) or absf(value) > 1000000:
				return "Invalid chart coordinates."
		if absf(view[4]) > 1.46 or view[5] < 4 or view[5] > 350:
			return "Invalid chart angle or zoom."
		chart_view = {"port": system_id * 10 + orbit, "center": Vector3(view[0], view[1], view[2]),
			"yaw": float(view[3]), "tilt": float(view[4]), "extent": float(view[5])}
	if not _unique_ids(data.visited, Atlas.COUNT, visited) or not _unique_ids(data.hints, Atlas.COUNT, hints):
		return "Invalid chart coordinates."
	var seen := {}
	for id in visited:
		seen[id] = true
	for id in hints:
		if seen.has(id):
			return "Duplicate chart hint."
	if not seen.has(system_id) or not seen.has(Atlas.HOME) or (waypoint != -1 and not known(waypoint)):
		return "Missing navigation coordinates."
	if orbit >= Atlas.planet_count(system_id) or departure % 10 >= Atlas.planet_count(departure / 10) or not seen.has(departure / 10):
		return "Unknown planet."
	for log_name in ["encounters", "warrants"]:
		for key in data[log_name]:
			if not _address(key) or not seen.has(int(key)):
				return "Invalid system log."
			var value: Variant = data[log_name][key]
			if log_name == "warrants":
				if not _whole(value, 9, 1) or wanted == 0:
					return "Invalid warrant."
				warrants[key] = int(value)
			elif value is String and value.length() <= 40:
				encounters[key] = value
			else:
				return "Invalid encounter log."
	for key in data.visits:
		if not _address(key) or not seen.has(int(key)) or not _whole(data.visits[key], (1 << Atlas.planet_count(int(key))) - 1, 1):
			return "Invalid docking log."
		visits[key] = int(data.visits[key])
	for key in data.surveys:
		if not _address(key) or not seen.has(int(key) / 10) or not _whole(data.surveys[key], 7):
			return "Invalid survey log."
		var system := int(key) / 10
		var planet := int(key) % 10
		if planet >= Atlas.planet_count(system) or not Atlas.planet(system, planet).landable:
			return "Invalid survey log."
		surveys[key] = int(data.surveys[key])
	if data.standing.size() != 4:
		return "Missing faction standing."
	for amount in data.standing:
		if not _whole(amount, 10, -10):
			return "Invalid faction standing."
	standing.assign(data.standing)
	for good in data.cargo:
		if not GOODS.has(good) or not _whole(data.cargo[good], capacity(pilot.ship), 1):
			return "Invalid cargo manifest."
		cargo[good] = int(data.cargo[good])
	if hold_used() > capacity(pilot.ship):
		return "Cargo exceeds available space."
	var receipts: Variant = data.get("cargo_prices", {})
	if not receipts is Dictionary:
		return "Invalid cargo receipts."
	for good in receipts:
		if not cargo.has(good) or not receipts[good] is Array or receipts[good].size() != cargo[good]:
			return "Cargo receipt does not match the hold."
		var prices: Array[int] = []
		for price in receipts[good]:
			if not _whole(price, 1000000):
				return "Invalid cargo purchase price."
			prices.append(int(price))
		cargo_prices[good] = prices
	if cabins > cabin_limit(pilot.ship) or cabins + stored_cabins > 2:
		return "Cabins exceed life support capacity."
	for hull in data.parked_damage:
		if not pilot.parked_ships.has(hull) or not _number(data.parked_damage[hull], 290):
			return "Invalid hangar damage log."
		parked_damage[hull] = float(data.parked_damage[hull])
	for key in data.pressure:
		if not key is String or key.get_slice_count("/") not in [2, 3] or not _address(key.get_slice("/", 0)) or not seen.has(int(key.get_slice("/", 0))) or not GOODS.has(key.get_slice("/", 1)):
			return "Unknown market."
		if key.get_slice_count("/") == 3:
			var yard: String = key.get_slice("/", 2)
			if key.get_slice("/", 1) != "scrap" or not _address(yard) or int(yard) < 1 or int(yard) >= Atlas.planet_count(int(key.get_slice("/", 0))):
				return "Unknown scrap yard."
		var order: Variant = data.pressure[key]
		if not order is Dictionary or not _whole(order.get("at"), jumps) or not _whole(order.get("count"), 12, -12):
			return "Invalid market history."
		pressure[key] = {"at": int(order.at), "count": int(order.count)}
	if not data.contract.is_empty():
		contract = Jobs.restore(data.contract)
		if contract.is_empty() or contract.serial != jobs_done or not known(contract.target) or not seen.has(contract.source):
			return "Invalid contract terms."
	if not board.restore(data.get("board"), self):
		return "Invalid service record."
	var sealed: int = contract.quantity if contract.get("kind") in ["delivery", "smuggling"] else board.active.get("tons", 0)
	if cargo.get("freight", 0) != sealed:
		return "Missing sealed shipment."
	var work_error := work.restore(data.get("work"), pilot, self)
	if not work_error.is_empty():
		return work_error
	if data.get("run") not in ["", "skirmish", "mining", "surface", "customs", "jail"] + SHIFTS or data.get("threat") not in ["", "Pirates", "Patrol", "Blockade", "Interceptors", "Siege", "Freighter", "Fugitive", "Escort wing", "Raiders"] or not data.get("shock") is bool:
		return "Unknown encounter."
	run = data.run
	threat = data.threat
	var checkpoint: Variant = data.get("shift", {})
	if not checkpoint is Dictionary or (run in SHIFTS) != (not checkpoint.is_empty()):
		return "Unexpected station shift."
	if run in SHIFTS:
		if not can_work(pilot, run) or checkpoint.get("seed") != shift_seed():
			return "Unavailable station shift."
		if not Work.RULES[run].valid_state(checkpoint):
			return "Invalid shift checkpoint."
		shift = checkpoint.duplicate(true)
	if run == "customs" and (pilot.phase != "market" or not needs_clearance()):
		return "Invalid port inspection."
	if run == "jail":
		if pilot.phase != "market" or orbit != 0 or needs_clearance() or board.elapsed < JAIL_SECONDS:
			return "Invalid customs custody."
		if not data.get("confiscated") is Dictionary or data.confiscated.is_empty():
			return "Missing customs receipt."
		var space := capacity(pilot.ship) - hold_used()
		for good in data.confiscated:
			if good not in RESTRICTED or not banned(system_id, good) or not _whole(data.confiscated[good], space, 1):
				return "Invalid confiscated cargo."
			confiscated[good] = int(data.confiscated[good])
			space -= confiscated[good]
		message = _custody_receipt()
	elif data.has("confiscated"):
		return "Unexpected customs receipt."
	if data.get("encounter") not in ["", "fugitive", "trader", "assassin", "patrol", "defense"] or not data.get("callsign") is String or data.callsign.length() > 64:
		return "Invalid intercepted ship."
	encounter = data.encounter
	callsign = data.callsign
	if not encounter.is_empty() and run != "skirmish":
		return "Unexpected interception."
	if not data.get("loot") is Array or data.loot.size() > 4 or (encounter != "trader" and not data.loot.is_empty()):
		return "Invalid canister log."
	for good in data.loot:
		if good not in MERCHANT_LOOT or good in loot:
			return "Unknown canister."
		loot.append(good)
	if (run == "skirmish") != (threat != "") or (data.shock and threat != "Siege"):
		return "Invalid encounter threat."
	if (run == "skirmish" and pilot.phase != "orbit") or (run == "mining" and (pilot.phase != "asteroids" or not Atlas.has_belt(system_id))) or (run == "surface" and (pilot.phase != "market" or not here().landable)):
		return "Invalid encounter phase."
	if not run.is_empty() and run not in SHIFTS and (not work.registered or pilot.ship.is_empty() or not pilot.tour_result.is_empty()):
		return "An active expedition requires a ship."
	if not _number(data.get("belt_distance"), 1152.1) or (run != "mining" and data.belt_distance != 0):
		return "Invalid belt progress."
	belt_distance = float(data.belt_distance)
	var limit := 96 if run == "mining" else (waves() * 3 if run == "skirmish" else 12) if pilot.phase == "orbit" else 0
	if encounter in ["trader", "fugitive"]:
		limit = 1
	if not _unique_ids(data.defeated, limit, defeated):
		return "Invalid encounter progress."
	if not data.get("merchant_disabled", false) is bool:
		return "Invalid freighter status."
	merchant_disabled = data.get("merchant_disabled", false)
	if merchant_disabled and (encounter != "trader" or not defeated.has(0) or "capsule" in loot):
		return "Inconsistent freighter surrender."
	# Earlier saves only recorded the identities of surviving canisters.
	if data.has("flight_systems"):
		if (pilot.phase != "orbit" and run != "mining") or not FlightState.valid_systems(data.flight_systems, pilot.autopilot):
			return "Invalid flight systems."
		flight_systems = data.flight_systems.duplicate()
	if data.has("canisters"):
		if encounter != "trader" or not defeated.has(0) or not data.canisters is Dictionary or data.canisters.size() != loot.size():
			return "Unexpected cargo canisters."
		for good in loot:
			var pod: Variant = data.canisters.get(good)
			if not pod is Dictionary or pod.size() != 5 or not _number(pod.get("lifetime"), MineralPickup.CARGO_LIFETIME) or not _number(pod.get("age"), pod.lifetime) or pod.age >= pod.lifetime:
				return "Invalid canister lifetime."
			for axis in ["x", "y", "z"]:
				var coordinate: Variant = pod.get(axis)
				if not (coordinate is int or coordinate is float) or not _number(absf(coordinate), 4096.0):
					return "Invalid canister position."
		canisters = data.canisters.duplicate(true)
	if not Sites.valid_state(data.expedition) or (not data.expedition.is_empty() and (run != "surface" or (data.expedition.auto and not pilot.autopilot))):
		return "Invalid surface checkpoint."
	if not data.expedition.is_empty():
		if int(data.expedition.surveyed) & ~int(surveys.get(str(system_id * 10 + orbit), 0)):
			return "Missing site survey."
		var op: Dictionary = data.expedition.operation
		var military := board.at_site(system_id, orbit)
		if military != (not op.is_empty()):
			return "Unexpected surface orders."
		if military and (op.kind != board.active.kind or data.expedition.selected != surface_target() or op.failed \
				or absf(op.hull - pilot.hull) > .001 or absf(op.shields - pilot.shields) > .001 \
				or absf(op.remaining - board.remaining()) > .01):
			return "Inconsistent deployment."
		if data.expedition.completed_site >= 0 and data.expedition.completed_site != surface_target():
			return "Unknown completed field objective."
	expedition = data.expedition.duplicate(true)
	if data.has("sunday"):
		sunday = Sunday.new()
		return sunday.restore(data.sunday, self, pilot)
	return ""
