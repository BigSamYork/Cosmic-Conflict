class_name CampaignState
extends RefCounted

const SCHEMA: int = 15
const Atlas := preload("res://scripts/star_atlas.gd")
const Voyage := preload("res://scripts/star_voyage.gd")
const DRIVE_COST := [6800, 62000, 415000]
const HULL_PRICES := {"emergency": 0, "rook": 600, "hawk": 4200, "titan": 37500, "bastion": 95000}
const REPAIR_RATE := 5
const FIRST_RESCUE_MINIMUM := 200
const RESCUE_PAY := 1000
const FINAL_RESCUE_PAY := 3000
const EMPTY_DEBRIEF := {"completion": 0, "hull": 0, "accuracy": 0, "shots": 0, "hits": 0, "rescue": 0}
const SKY_TIMES := ["Twilight", "Morning", "Day", "Midnight"]
var sky_quarter := 2
var headlight := false
const FLARE_CAPACITY: int = 3
const SECONDARIES: Dictionary = {
	"concussion": {"name": "Concussion", "ammo": 1},
	"swarm": {"name": "Swarm Rockets", "ammo": 2},
	"emp": {"name": "EMP Nova", "ammo": 3}
}
const POWER_MODES: Array[String] = ["balanced", "weapons", "shields", "engines"]
const PHASES: Array[String] = ["launch", "ground", "ground_boss", "orbit", "orbit_boss", "asteroids", "docking", "market"]
const SHIPS: Dictionary = {
	"rook": {"name": "Rook Scout", "cost": 300, "shield": 100.0, "hull": 100.0, "response": 1.0, "ammo": 6, "radius": 0.6},
	"hawk": {"name": "Vector Hawk", "cost": 900, "shield": 80.0, "hull": 80.0, "response": 1.35, "ammo": 8, "radius": 0.48},
	"titan": {"name": "Aegis Titan", "cost": 2400, "shield": 160.0, "hull": 240.0, "response": 0.7, "ammo": 12, "radius": 0.85},
	"bastion": {"name": "Nova Bastion", "cost": 3600, "shield": 220.0, "hull": 200.0, "response": 0.8, "ammo": 16, "radius": 0.78},
	"emergency": {"name": "Rescue Skiff", "cost": 0, "shield": 45.0, "hull": 50.0, "response": 0.85, "ammo": 3, "radius": 0.55}
}

var phase: String = "ground"
var sector: String = "ignis"
var cleared_sectors: Array[String] = []
var required_sectors: Array[String] = SectorCatalog.AVAILABLE.duplicate()
var replays_unlocked: bool = false
var operation_id: String = Crypto.new().generate_random_bytes(16).hex_encode()
var tour: int = 1
var tour_start: Dictionary = {}
var tour_best_streak: int = 0
var hull_damage: float = 0.0
var damage_history_complete: bool = true
var tour_damage_complete: bool = true
var tour_result: Dictionary = {}
var ship: String = "rook"
var parked_ships: Array[String] = []
var vespera_boarding := ""
var xylo_reeds := ""
var rescue_method := ""
var home_manifest: Dictionary = {}
var homecoming_pending := false
const METHODS := {
	"ignis":["mold","backup"], "cryo":["converter","backup"], "vespera":["quiet","covered"],
	"xylo":["pallet","backup","brood_passage","detour"], "thalassa":["cradle","backup"],
	"kharon":["relay","courier","backup"]
}

func first_rescue() -> bool:
	return not flying_relief() and voyage.run.is_empty() and tour == 1 and not cleared_sectors.has(sector)

func flying_relief() -> bool:
	return voyage.sunday != null and voyage.sunday.flying

func timing_run() -> bool:
	return flying_relief() and voyage.sunday.timing()

func line_run() -> bool:
	return flying_relief() and voyage.sunday.jo != null

func escort_lost() -> bool:
	const Convoy := preload("res://scripts/rescue_convoy.gd")
	return voyage.enabled and voyage.run.is_empty() and sector in Convoy.ROLES and voyage.escort_damage >= Convoy.HULL

var credits: int = 0
var earned: int = 0
var spent: int = 0
var purchase_counts: Dictionary = {}
var primary_level: int = 0
var shield_level: int = 0
var heat_sink_level: int = 0
var hull_armor_level: int = 0
var power_mode: String = "balanced"
var secondary: bool = false
var swarm_launcher: bool = false
var emp_launcher: bool = false
var selected_secondary: String = "concussion"
var countermeasures: bool = false
var flares: int = 0
var ammo: int = 0
var hull: float = 100.0
var shields: float = 100.0
var sortie_id: int = 1
var settled_sortie_id: int = 0
var last_result: String = "new"
var assisted: bool = false
var combo_kills: int = 0
var best_streak: int = 0
var combat_score: int = 0
var combo_bonus_credits: int = 0
var tractor: bool = false
var autopilot := false
var legacy_deflector := false
var voyage := Voyage.new()
var mineral_credits: int = 0
var stats: Dictionary = {"enemies": 0, "bosses": 0, "asteroids": 0, "shots": 0, "hits": 0, "ejections": 0, "sorties": 0, "minerals": 0, "chain_rocks": 0, "radars": 0, "webs": 0, "pirates": 0, "eggs": 0, "guardians": 0}
var sortie_start_shots: int = 0
var sortie_start_hits: int = 0
var accuracy_bonus_credits: int = 0
var debrief: Dictionary = EMPTY_DEBRIEF.duplicate()

## Neither a new worker nor a grounded owner can claim an ejection skiff.
func start_voyage(grounded_rook := true) -> void:
	voyage.enabled = true
	voyage.work.start(grounded_rook)
	phase = "market"
	settled_sortie_id = sortie_id
	ship = "rook" if grounded_rook else ""
	hull = Voyage.Work.GROUNDED_HULL if grounded_rook else 0.0
	shields = 0.0
	voyage.fuel = 0
	voyage.visits[str(Atlas.HOME)] = 1
	voyage.message = "Start at the sink. A good shift earns a reference for the next job."
	if grounded_rook:
		voyage.message = "Your Rook is grounded at Berth 4. Start at the sink and earn the deck chief's signature for a 60 CR mount repair."

func shield_capacity() -> float:
	if voyage.enabled and not legacy_deflector:
		return 0.0 if ship.is_empty() or shield_level == 0 else float(SHIPS[ship].shield) + (shield_level - 1) * 25.0
	return 0.0 if ship.is_empty() else float(SHIPS[ship]["shield"]) + shield_level * 25.0

func hull_capacity() -> float:
	return 0.0 if ship.is_empty() else float(SHIPS[ship]["hull"]) + hull_armor_level * 25.0

func owns_secondary(weapon: String) -> bool:
	match weapon:
		"concussion": return secondary
		"swarm": return swarm_launcher
		"emp": return emp_launcher
	return false

func select_secondary(weapon: String) -> String:
	if not tour_result.is_empty():
		return "Continue to the next tour before changing the completed loadout."
	if not SECONDARIES.has(weapon):
		return "Unknown secondary weapon station."
	if ship.is_empty() or not owns_secondary(weapon):
		return "Purchase that weapon station at Astra Market first."
	selected_secondary = weapon
	return ""

func reward(amount: int) -> void:
	assert(amount >= 0)
	credits += amount
	earned += amount

func combo_multiplier() -> int:
	return 4 if combo_kills >= 10 else 2 if combo_kills >= 5 else 1

func record_combat_kill(base_credits: int) -> int:
	assert(base_credits > 0)
	combo_kills += 1
	best_streak = maxi(best_streak, combo_kills)
	tour_best_streak = maxi(tour_best_streak, combo_kills)
	var payout: int = base_credits * combo_multiplier()
	combat_score += payout * 10
	return payout

func break_combo() -> void:
	combo_kills = 0

func collect_mineral() -> void:
	stats["minerals"] += 1

func escort_hit(destroyed: bool) -> String:
	break_combo()
	var fine := mini(credits, 120 if destroyed else 8)
	credits -= fine
	spent += fine
	voyage.record_crime(3 if destroyed else 1)
	voyage.change_standing(0, -4 if destroyed else -1)
	return "%s / %d CR FINE / WANTED %d" % ["ESCORT LOST" if destroyed else "FRIENDLY FIRE", fine, voyage.wanted]

func has_distress_signal() -> bool:
	if voyage.sunday != null and not voyage.sunday.pin.is_empty() and voyage.sunday.target() == voyage.system_id:
		return false
	return voyage.ready(self) and Atlas.RESCUES.has(voyage.system_id) and Atlas.RESCUES[voyage.system_id] not in cleared_sectors

func rescue_pay(destination: String) -> int:
	if required_sectors == SectorCatalog.AVAILABLE and cleared_sectors.size() == required_sectors.size() - 1 \
			and destination in required_sectors and destination not in cleared_sectors:
		return FINAL_RESCUE_PAY
	return RESCUE_PAY

func dock(completed: bool, progressive_repair: bool = false, landed_hull: float = -1.0) -> void:
	var settling := settled_sortie_id != sortie_id
	var relief := flying_relief()
	var failed := completed and escort_lost()
	if settling:
		if voyage.enabled:
			voyage.seat_cantina()
		debrief = EMPTY_DEBRIEF.duplicate()
		debrief["shots"] = stats["shots"] - sortie_start_shots
		debrief["hits"] = stats["hits"] - sortie_start_hits
		if failed:
			rescue_method = ""
			if sector == "xylo":
				xylo_reeds = ""
		elif completed and relief:
			stats.sorties += 1
		elif completed:
			if voyage.enabled:
				debrief.rescue = rescue_pay(sector)
				reward(debrief.rescue)
			if first_rescue() and rescue_method in METHODS[sector]:
				home_manifest[sector] = rescue_method
				# The first rescue guarantees a starter upgrade even if no hoop
				# was collected. Docking again or loading a save cannot repeat it.
				if not voyage.enabled and stats["sorties"] == 0 and stats["bosses"] >= 2 and credits < FIRST_RESCUE_MINIMUM:
					debrief["rescue"] = FIRST_RESCUE_MINIMUM - credits
					reward(debrief["rescue"])
			stats["sorties"] += 1
			if not cleared_sectors.has(sector):
				cleared_sectors.append(sector)
			if tour_complete():
				replays_unlocked = true
		settled_sortie_id = sortie_id
		last_result = "escort_lost" if failed else "relief" if completed and relief else "completed" if completed else "ejected"
	phase = "market"
	break_combo()
	if (progressive_repair or voyage.enabled) and completed and not ship.is_empty():
		var incoming := landed_hull if landed_hull >= 0.0 else hull
		hull = clampf(incoming, 1.0, hull_capacity())
	else:
		hull = hull_capacity()
	shields = shield_capacity()
	if voyage.enabled and completed and settling:
		voyage.reset_encounter()
		if relief:
			voyage.message = voyage.sunday.land(self)
			voyage.defense_damage = 0
		elif failed:
			voyage.message = "Convoy destroyed. The %s rescue failed. Return to the planet to try again." % SectorCatalog.name_for(sector)
		else:
			voyage.message = "%s evacuated. +%d CR. %s" % [SectorCatalog.name_for(sector), debrief.rescue, voyage.intel(self)]
		if not voyage.board.active.is_empty() and voyage.board.remaining() <= 0.:
			var summary := voyage.message
			voyage.board.cancel(voyage, "Deadline missed.")
			voyage.message = summary + " " + voyage.message
	if completed and not relief and not failed and tour_complete() and tour_result.is_empty():
		homecoming_pending = tour == 1 and required_sectors.size() == SectorCatalog.AVAILABLE.size()
		_seal_tour()

func tour_complete() -> bool:
	for id in required_sectors:
		if not cleared_sectors.has(id):
			return false
	return true

func health_multiplier() -> float:
	return 1.0 + 0.25 * mini(tour - 1, 4)

func totals() -> Dictionary:
	var result: Dictionary = stats.duplicate()
	for key in ["earned", "spent", "combat_score", "combo_bonus_credits", "mineral_credits", "accuracy_bonus_credits", "best_streak", "hull_damage"]:
		result[key] = get(key)
	return result

# JSON rounds fractional damage, so a later tour can otherwise subtract
# two reloaded totals and disagree with its frozen debrief. Record damage
# to a millionth of a point. Live hull and shield values are unaffected.
static func _recorded_damage(points: float) -> float:
	return roundf(points * 1_000_000.0) / 1_000_000.0

func tour_totals() -> Dictionary:
	var result: Dictionary = totals()
	for key: String in result:
		result[key] -= tour_start.get(key, 0)
	result["hull_damage"] = _recorded_damage(result["hull_damage"])
	result["best_streak"] = tour_best_streak
	return result

func _seal_tour() -> void:
	hull_damage = maxf(_recorded_damage(hull_damage), tour_start.get("hull_damage", 0.0))
	var loadout: Dictionary = {"ship": ship, "power_mode": power_mode, "selected_secondary": selected_secondary}
	for key in CampaignHonors.LOADOUT_COUNTERS + CampaignHonors.LOADOUT_FLAGS:
		loadout[key] = get(key)
	var metrics: Dictionary = tour_totals()
	var score: int = CampaignHonors.rating(metrics, tour_damage_complete)
	tour_result = {
		"operation_id": operation_id, "tour": tour, "completed_at": Time.get_datetime_string_from_system(true) + "Z",
		"assisted": assisted, "damage_complete": tour_damage_complete, "lifetime_damage_complete": damage_history_complete,
		"totals": metrics, "lifetime": totals(), "loadout": loadout, "rating": score, "rank": CampaignHonors.rank_for(score),
		"sectors": required_sectors.duplicate()
	}

func continue_tour() -> String:
	if phase != "market" or tour_result.is_empty():
		return "Complete every planet in this tour and dock before continuing."
	if tour >= 1000000000:
		return "The saved tour counter has reached its supported limit."
	tour_start = totals()
	tour += 1
	homecoming_pending = false
	rescue_method = ""
	tour_best_streak = 0
	tour_damage_complete = true
	tour_result = {}
	required_sectors = SectorCatalog.AVAILABLE.duplicate()
	cleared_sectors.clear()
	last_result = "new"
	break_combo()
	sortie_start_shots = stats["shots"]
	sortie_start_hits = stats["hits"]
	debrief = EMPTY_DEBRIEF.duplicate()
	return ""

func eject() -> void:
	if ship.is_empty() or not voyage.work.registered or not tour_result.is_empty():
		return
	stats["ejections"] += 1
	if sector == "xylo" and first_rescue():
		xylo_reeds = ""
	rescue_method = ""
	vespera_boarding = ""
	ship = ""
	headlight = false
	primary_level = 0
	shield_level = 0
	heat_sink_level = 0
	hull_armor_level = 0
	power_mode = "balanced"
	secondary = false
	swarm_launcher = false
	emp_launcher = false
	selected_secondary = "concussion"
	countermeasures = false
	flares = 0
	ammo = 0
	tractor = false
	autopilot = false
	legacy_deflector = false
	if voyage.enabled:
		voyage.lost_ship()
	dock(false)

func can_visit(destination: String) -> bool:
	return SectorCatalog.AVAILABLE.has(destination) and (not cleared_sectors.has(destination) or replays_unlocked)

func depart(destination: String, relief := false) -> String:
	if phase != "market":
		return "Choose a destination while docked at Astra Market."
	if not tour_result.is_empty():
		return "Choose Continue in the campaign debrief before departing on the next tour."
	if ship.is_empty():
		return "Obtain a replacement ship before leaving the station."
	if not SectorCatalog.AVAILABLE.has(destination):
		return "That sector is not available in this build."
	if relief:
		if not voyage.ready(self) or voyage.sunday == null or voyage.sunday.pin != destination \
				or (voyage.sunday.jo == null and voyage.sunday.stage != Voyage.Sunday.Stage.LOADED):
			return "Choose a kitchen and buy its cargo before launching."
		if voyage.sunday.jo != null and voyage.sunday.jo.phase not in [Voyage.Sunday.Line.Phase.TRIALS, Voyage.Sunday.Line.Phase.RESCUE] and not voyage.sunday.jo.watch:
			return "Resolve the Sunday Line call before launching."
	elif voyage.sunday != null and voyage.sunday.locked():
		return "Finish Jo's distress call before departing."
	elif voyage.sunday != null and voyage.sunday.pin == destination:
		return "Release this route under Jobs > Sunday Pay before launching a regular rescue."
	elif not can_visit(destination):
		return "Clear the remaining available sectors before starting a replay."
	if voyage.enabled and (not voyage.ready(self) or voyage.here().story != destination):
		return "Jump to the distress beacon and enter the planet's orbit first."
	if relief:
		voyage.sunday.launch(self)
		voyage.defense_damage = 0
	voyage.escort_damage = 0
	voyage.reset_encounter()
	sector = destination
	rescue_method = ""
	vespera_boarding = ""
	select_sky(Time.get_time_dict_from_system().second)
	sortie_id += 1
	phase = "launch"
	if line_run() and (voyage.sunday.jo.phase == Voyage.Sunday.Line.Phase.RESCUE or voyage.sunday.jo.watch):
		phase = "orbit"
	last_result = "departed"
	break_combo()
	sortie_start_shots = stats["shots"]
	sortie_start_hits = stats["hits"]
	return ""

func select_sky(second: int) -> void:
	sky_quarter = clampi(second, 0, 59) / 15

func price(item: String) -> int:
	if voyage.enabled:
		if item == "rook" and not voyage.work.registered and not voyage.work.grounded:
			return Voyage.Work.CREW_PRICE
		if item in HULL_PRICES:
			return HULL_PRICES[item]
		match item:
			"shield": return 650 if shield_level == 0 else 5400
			"primary": return 1900 if primary_level == 0 else 18500
			"armor": return 1450 if hull_armor_level == 0 else 14750
			"cooling": return 1150 if heat_sink_level == 0 else 10400
			"tractor": return 1050
			"secondary": return 900
			"swarm": return 3800
			"emp": return 5100
			"countermeasures": return 700
	match item:
		"scanner": return 1700
		"scoops": return 850
		"analyzer": return 6300
		"camera": return 2700
		"cabin": return 2200
		"fuel_pod": return 750
		"drive": return DRIVE_COST[mini(2, voyage.drive)]
		"autopilot": return 1250
		"repair": return REPAIR_RATE * ceili(maxf(0.0, hull_capacity() - hull))
		"patch": return mini(price("repair"), REPAIR_RATE * 5)
		"amnesty": return voyage.wanted * 80
		"rook", "hawk", "titan", "bastion", "emergency": return int(SHIPS[item]["cost"])
		"primary": return 250 * (primary_level + 1)
		"shield": return 200 + shield_level * 100
		"cooling": return 180 + heat_sink_level * 120
		"secondary": return 220
		"swarm": return 500
		"emp": return 650
		"countermeasures": return 240
		"flare_reload": return 60
		"ammo": return 75
		"tractor": return 400
		"headlight": return 200
		"armor": return 240 + hull_armor_level * 120
	return -1

func drive_requirement() -> String:
	if voyage.drive >= 3:
		return "Hyperdrive is fully upgraded."
	if shield_capacity() <= 0:
		return "Fit a deflector before installing the first hyperdrive upgrade."
	if voyage.drive >= 1 and mini(primary_level, mini(hull_armor_level, heat_sink_level)) < voyage.drive:
		return "Requires tier %d weapons, hull plating and cooling." % voyage.drive
	if voyage.drive == 2 and (shield_level < 2 or ship not in ["titan", "bastion"]):
		return "Requires a Titan or Bastion and a tier 2 deflector."
	return ""

func purchase(item: String) -> String:
	if voyage.sunday != null and voyage.sunday.jo != null and voyage.sunday.jo.kit_bay() and item in SHIPS:
		return "Release Gant to the clinic before changing hulls."
	if phase != "market" or not voyage.run.is_empty():
		return "Purchases are only available at Astra Market."
	if not tour_result.is_empty():
		return "Continue to the next tour before changing the completed loadout."
	if not voyage.work.registered:
		if voyage.work.reputation < Voyage.Work.SIGNATURE:
			return "Earn the deck chief's signature on the hangar crew first."
		if voyage.work.grounded:
			if item != "repair" or ship != "rook" or hull != Voyage.Work.GROUNDED_HULL:
				return "The grounded Rook requires a full repair."
		elif item != "rook":
			return "The crew sale covers one Rook Scout."
	var cost: int = price(item)
	if cost < 0:
		return "Unknown market item."
	if item == "drive" and not drive_requirement().is_empty():
		return drive_requirement()
	if item == "autopilot" and autopilot:
		return "Autopilot is already fitted."
	if item in Voyage.FLAGS and voyage.get(item):
		return "This system is already fitted."
	if item == "cabin" and voyage.cabins >= Voyage.cabin_limit(ship):
		return "No cabin berths available on this hull."
	if item == "fuel_pod" and (not voyage.enabled or voyage.fuel_pods >= Voyage.MAX_PODS):
		return "No external pod mounts available."
	if SHIPS.has(item) and voyage.board.active.get("cabins", 0) > Voyage.cabin_limit(item):
		return "This hull cannot support your current passengers."
	if item in ["patch", "repair", "amnesty"] and cost <= 0:
		return "No service required."
	if SHIPS.has(item) and voyage.free_hold(item) < 0:
		return "Unload cargo before changing to a smaller hull."
	if item == "emergency" and (not ship.is_empty() or credits >= price("rook")):
		return "The free rescue ship is available only when no replacement is affordable."
	if item == ship:
		return "This ship is already equipped."
	if parked_ships.has(item):
		return "Already in your hangar. Switch to this hull for free."
	if not SHIPS.has(item) and ship.is_empty():
		return "Obtain a ship before purchasing equipment."
	if item == "primary" and primary_level >= 2:
		return "Primary weapon is already at maximum level."
	if item == "shield" and shield_level >= 2:
		return "Shield capacity is already at maximum level."
	if item == "cooling" and heat_sink_level >= 2:
		return "Cooling vents are already at maximum level."
	if item == "armor" and hull_armor_level >= 2:
		return "Hull armor is already at maximum level."
	if item == "secondary" and secondary:
		return "Concussion launcher is already fitted."
	if item in ["swarm", "emp"] and owns_secondary(item):
		return "That secondary weapon station is already fitted."
	if item == "tractor" and tractor:
		return "Tractor beam is already fitted."
	if item == "headlight" and headlight:
		return "Forward headlight is already fitted."
	if item == "countermeasures" and countermeasures:
		return "Countermeasure pod is already fitted."
	if item == "flare_reload" and not countermeasures:
		return "Fit a countermeasure pod first."
	if item == "flare_reload" and flares >= FLARE_CAPACITY:
		return "Countermeasure pod is already full."
	if item == "ammo" and not (secondary or swarm_launcher or emp_launcher):
		return "Fit a secondary weapon station first."
	if item == "ammo" and ammo >= int(SHIPS[ship]["ammo"]):
		return "Secondary ammunition bay is full."
	if credits < cost:
		return "Not enough credits: this item costs %d." % cost
	credits -= cost
	spent += cost
	if cost > 0:
		purchase_counts[item] = int(purchase_counts.get(item, 0)) + 1
	if SHIPS.has(item):
		_equip_hull(item)
	elif item == "drive":
		voyage.drive += 1
	elif item == "autopilot":
		autopilot = true
	elif item in Voyage.FLAGS:
		voyage.set(item, true)
	elif item == "cabin":
		voyage.cabins += 1
	elif item == "fuel_pod":
		voyage.fuel_pods += 1
	elif item in ["patch", "repair"]:
		hull = minf(hull_capacity(), hull + float(cost) / REPAIR_RATE)
		if voyage.sunday != null and voyage.sunday.sol != null and not voyage.sunday.sol.lot.is_empty():
			voyage.sunday.sol.lot.repairs += cost
	elif item == "amnesty":
		voyage.wanted = 0
		voyage.warrants.clear()
	elif item == "primary":
		primary_level += 1
	elif item == "shield":
		shield_level += 1
	elif item == "cooling":
		heat_sink_level += 1
	elif item == "secondary":
		secondary = true
		ammo = mini(ammo + 3, int(SHIPS[ship]["ammo"]))
	elif item in ["swarm", "emp"]:
		if item == "swarm":
			swarm_launcher = true
		else:
			emp_launcher = true
		ammo = mini(ammo + 3, int(SHIPS[ship]["ammo"]))
		if not owns_secondary(selected_secondary):
			selected_secondary = item
	elif item == "ammo":
		ammo = mini(ammo + 6, int(SHIPS[ship]["ammo"]))
	elif item == "tractor":
		tractor = true
	elif item == "headlight":
		headlight = true
	elif item == "armor":
		hull_armor_level += 1
		hull = hull + 25.0 if voyage.enabled else hull_capacity()
	elif item == "countermeasures":
		countermeasures = true
		flares = FLARE_CAPACITY
	elif item == "flare_reload":
		flares = FLARE_CAPACITY
	if not voyage.work.registered:
		voyage.work.registered = true
		voyage.work.grounded = false
		voyage.fuel = Voyage.Work.TANK_FILL
		voyage.message = "Rook registered. Load grain at the exchange and sell it at Caph. Need cash? The station still hires crew."
		if item == "repair":
			voyage.message = "Rook repaired and cleared to fly. 20 units of fuel aboard. Check Rill's offer under Jobs > Sunday Pay, or load Grain in Trade for Caph."
	hull = clampf(hull, 0.0, hull_capacity())
	shields = shield_capacity()
	return ""

func _equip_hull(item: String) -> void:
	parked_ships.erase(item)
	if not ship.is_empty() and ship != "emergency":
		parked_ships.append(ship)
		if voyage.enabled:
			voyage.parked_damage[ship] = maxf(0.0, hull_capacity() - hull)
	ship = item
	voyage.transfer_fuel(item)
	var berths := voyage.cabins + voyage.stored_cabins
	voyage.cabins = mini(berths, Voyage.cabin_limit(item))
	voyage.stored_cabins = berths - voyage.cabins
	ammo = mini(ammo, int(SHIPS[ship]["ammo"]))
	hull = maxf(1.0, hull_capacity() - float(voyage.parked_damage.get(ship, 0)))
	voyage.parked_damage.erase(ship)
	shields = shield_capacity()

func switch_hull(item: String) -> String:
	if voyage.sunday != null and voyage.sunday.jo != null and voyage.sunday.jo.kit_bay():
		return "Release Gant to the clinic before changing hulls."
	if phase != "market" or not voyage.run.is_empty() or not tour_result.is_empty() or not parked_ships.has(item):
		return "Only a parked hull can be selected at Astra Market."
	if voyage.free_hold(item) < 0:
		return "Unload cargo before switching to a smaller hull."
	if voyage.board.active.get("cabins", 0) > Voyage.cabin_limit(item):
		return "This hull cannot support your current passengers."
	_equip_hull(item)
	return ""

func to_dict() -> Dictionary:
	return {"schema": SCHEMA, "phase": phase, "sector": sector, "sky_quarter": sky_quarter, "headlight": headlight, "cleared_sectors": cleared_sectors.duplicate(), "replays_unlocked": replays_unlocked, "ship": ship, "credits": credits, "earned": earned, "spent": spent,
		"autopilot": autopilot, "legacy_deflector": legacy_deflector, "voyage": voyage.to_dict(),
		"vespera_boarding": vespera_boarding, "parked_ships": parked_ships.duplicate(), "purchase_counts": purchase_counts.duplicate(), "primary_level": primary_level, "shield_level": shield_level, "heat_sink_level": heat_sink_level, "power_mode": power_mode, "secondary": secondary, "ammo": ammo,
		"rescue_method": rescue_method, "xylo_reeds": xylo_reeds,
		"home_manifest": home_manifest.duplicate(), "homecoming_pending": homecoming_pending,
		"hull": hull, "shields": shields, "sortie_id": sortie_id, "settled_sortie_id": settled_sortie_id,
		"last_result": last_result, "assisted": assisted, "stats": stats.duplicate(),
		"combo_kills": combo_kills, "best_streak": best_streak, "combat_score": combat_score, "combo_bonus_credits": combo_bonus_credits,
		"tractor": tractor, "mineral_credits": mineral_credits, "hull_armor_level": hull_armor_level,
		"sortie_start_shots": sortie_start_shots, "sortie_start_hits": sortie_start_hits,
		"accuracy_bonus_credits": accuracy_bonus_credits, "debrief": debrief.duplicate(),
		"swarm_launcher": swarm_launcher, "emp_launcher": emp_launcher, "selected_secondary": selected_secondary,
		"countermeasures": countermeasures, "flares": flares,
		"operation_id": operation_id, "tour": tour, "tour_start": tour_start.duplicate(true),
		"tour_best_streak": tour_best_streak, "hull_damage": hull_damage,
		"damage_history_complete": damage_history_complete, "tour_damage_complete": tour_damage_complete,
		"tour_result": tour_result.duplicate(true), "required_sectors": required_sectors.duplicate()}

func copy() -> CampaignState:
	var result := new()
	var error: String = result.restore(to_dict())
	assert(error.is_empty(), error)
	return result

func restore(source: Dictionary) -> String:
	var data: Dictionary = source.duplicate(true)
	if not data.has("schema") or not _whole(data["schema"]) or int(data["schema"]) < 1 or int(data["schema"]) > SCHEMA:
		return "Unsupported or missing save version."
	var source_schema: int = int(data["schema"])
	if data.get("vespera_boarding", "") not in ["", "quiet", "covered"]:
		return "Invalid Vespera boarding outcome."
	vespera_boarding = data.get("vespera_boarding", "")
	var method: Variant = data.get("rescue_method", vespera_boarding)
	if method != "" and method not in METHODS.get(data.get("sector"), []):
		return "Invalid current rescue method."
	# Older mid-flight saves still know which pallet the pilot loaded.
	var known_reeds: String = method if data.get("sector") == "xylo" and method in ["pallet", "backup"] else ""
	if data.get("xylo_reeds", "") not in ["", "pallet", "backup"]:
		return "Invalid Xylo reed transfer."
	xylo_reeds = data.get("xylo_reeds", known_reeds)
	var arrivals: Variant = data.get("home_manifest", {})
	if not arrivals is Dictionary or not data.get("homecoming_pending", false) is bool:
		return "Invalid homecoming record."
	for destination in arrivals:
		if not METHODS.has(destination) or arrivals[destination] not in METHODS[destination]:
			return "Invalid arrival in Astra's manifest."
	rescue_method = method
	home_manifest = arrivals.duplicate()
	homecoming_pending = data.get("homecoming_pending", false)
	var receipts: Variant = data.get("purchase_counts", {})
	if not receipts is Dictionary:
		return "Invalid market purchase history."
	for item in receipts:
		if not item is String or price(item) < 0 or not _whole(receipts[item]):
			return "Invalid market receipt."
	if source_schema == 1:
		data["heat_sink_level"] = 0
		data["power_mode"] = "balanced"
	if source_schema < 3:
		data["combo_kills"] = 0
		data["best_streak"] = 0
		data["combat_score"] = 0
		data["combo_bonus_credits"] = 0
	if source_schema < 4:
		data["tractor"] = false
		data["mineral_credits"] = 0
		if data.has("stats") and data["stats"] is Dictionary:
			data["stats"]["minerals"] = 0
			data["stats"]["chain_rocks"] = 0
	if source_schema < 5:
		data["hull_armor_level"] = 0
		data["accuracy_bonus_credits"] = 0
		data["debrief"] = EMPTY_DEBRIEF.duplicate()
		if data.has("stats") and data["stats"] is Dictionary:
			data["sortie_start_shots"] = data["stats"].get("shots", 0)
			data["sortie_start_hits"] = data["stats"].get("hits", 0)
			for key in ["radars", "webs", "pirates"]:
				data["stats"][key] = 0
	if source_schema < 6:
		data["swarm_launcher"] = false
		data["emp_launcher"] = false
		data["selected_secondary"] = "concussion"
	if source_schema < 7:
		data["countermeasures"] = false
		data["flares"] = 0
	if source_schema < 8:
		data["sector"] = "ignis"
		data["cleared_sectors"] = []
		if data.has("stats") and data["stats"] is Dictionary and _whole(data["stats"].get("sorties", -1)) and data["stats"]["sorties"] > 0:
			data["cleared_sectors"] = ["ignis"]
	if source_schema < 9:
		data["replays_unlocked"] = data.has("cleared_sectors") and data["cleared_sectors"] is Array and data["cleared_sectors"].has("ignis") and data["cleared_sectors"].has("cryo")
	if source_schema < 10 and data.has("stats") and data["stats"] is Dictionary:
		data["stats"]["eggs"] = 0
		data["stats"]["guardians"] = 0
	if source_schema < 11:
		data["operation_id"] = JSON.stringify(source).sha256_text().left(32)
		data["tour"] = 1
		data["tour_start"] = {}
		data["tour_best_streak"] = data.get("best_streak", 0)
		data["hull_damage"] = 0.0
		data["damage_history_complete"] = false
		data["tour_damage_complete"] = false
		data["tour_result"] = {}
	if source_schema < 12:
		if source_schema == 11 and data.get("phase") == "market" and data.get("cleared_sectors") is Array and data["cleared_sectors"].size() == 4 and data.get("ship", "") != "" and data.get("tour_result") is Dictionary and data["tour_result"].is_empty():
			return "Completed legacy campaign is missing its frozen result."
		data["required_sectors"] = SectorCatalog.AVAILABLE.duplicate()
		if data.get("tour_result") is Dictionary and not data["tour_result"].is_empty():
			data["required_sectors"] = SectorCatalog.LEGACY.duplicate()
		elif source_schema < 11 and data.get("phase") == "market" and data.get("cleared_sectors") is Array and data["cleared_sectors"].size() == 4 and data.get("ship", "") != "":
			data["required_sectors"] = SectorCatalog.LEGACY.duplicate()
	if source_schema < 13:
		data["sky_quarter"] = 2
		data["headlight"] = false
	if not _whole(data.get("sky_quarter")) or data["sky_quarter"] > 3 or not data.get("headlight") is bool:
		return "Invalid sector lighting or headlight."
	if data["headlight"] and data.get("ship") == "":
		return "Headlight requires a ship."
	data["schema"] = SCHEMA
	for key in ["phase", "sector", "ship", "last_result", "power_mode", "selected_secondary"]:
		if not data.has(key) or not data[key] is String:
			return "Invalid save field: " + key
	if not PHASES.has(data["phase"]) or (data["ship"] != "" and not SHIPS.has(data["ship"])):
		return "Unknown phase or ship in save."
	if not SectorCatalog.AVAILABLE.has(data["sector"]):
		return "Unknown or unavailable sector in save."
	if source_schema < 12 and (not SectorCatalog.LEGACY.has(data["sector"]) or data["ship"] in ["titan", "bastion"]):
		return "Sector or player battleship was unavailable in this save version."
	if source_schema < 9 and data["sector"] not in ["ignis", "cryo"]:
		return "Sector was unavailable in this save version."
	if source_schema < 10 and data["sector"] == "xylo":
		return "Xylo-Mire was unavailable in this save version."
	if not data.has("cleared_sectors") or not data["cleared_sectors"] is Array:
		return "Missing cleared-sector progress."
	var seen: Array[String] = []
	for destination in data["cleared_sectors"]:
		if not destination is String or not SectorCatalog.AVAILABLE.has(destination) or seen.has(destination):
			return "Invalid or duplicate cleared sector."
		if source_schema < 9 and destination not in ["ignis", "cryo"]:
			return "Cleared sector was unavailable in this save version."
		if source_schema < 10 and destination == "xylo":
			return "Xylo-Mire completion is invalid for this save version."
		if source_schema < 12 and not SectorCatalog.LEGACY.has(destination):
			return "Expansion sector completion is invalid for this save version."
		seen.append(destination)
	if not data.get("required_sectors") is Array or (data["required_sectors"] != SectorCatalog.AVAILABLE and data["required_sectors"] != SectorCatalog.LEGACY):
		return "Invalid tour sector requirements."
	if not ["new", "departed", "completed", "relief", "ejected", "escort_lost"].has(data["last_result"]):
		return "Unknown sortie result."
	if not POWER_MODES.has(data["power_mode"]):
		return "Unknown reactor power mode."
	if not SECONDARIES.has(data["selected_secondary"]):
		return "Unknown secondary weapon station."
	for key in ["credits", "earned", "spent", "primary_level", "shield_level", "heat_sink_level", "hull_armor_level", "ammo", "flares", "sortie_id", "settled_sortie_id", "combo_kills", "best_streak", "combat_score", "combo_bonus_credits", "mineral_credits", "sortie_start_shots", "sortie_start_hits", "accuracy_bonus_credits"]:
		if not data.has(key) or not _whole(data[key]):
			return "Invalid save counter: " + key
	for key in ["secondary", "swarm_launcher", "emp_launcher", "countermeasures", "assisted", "tractor", "replays_unlocked"]:
		if not data.has(key) or not data[key] is bool:
			return "Invalid save flag: " + key
	if not data.has("tour") or not _whole(data["tour"]) or data["tour"] < 1:
		return "Invalid campaign tour."
	if data["replays_unlocked"] and data["tour"] == 1 and not (seen.has("ignis") and seen.has("cryo")):
		return "Replay access requires the original sector clears."
	if seen.size() == data["required_sectors"].size() and not data["replays_unlocked"]:
		return "Completed available sectors must retain replay access."
	if source_schema == 9 and seen.size() == 3 and not data["replays_unlocked"]:
		return "Completed legacy sectors must retain their replay entitlement."
	for key in ["hull", "shields"]:
		if not data.has(key) or not (data[key] is float or data[key] is int) or not is_finite(float(data[key])) or float(data[key]) < 0.0:
			return "Invalid ship health: " + key
	if not data.has("stats") or not data["stats"] is Dictionary:
		return "Missing campaign statistics."
	for key: String in stats:
		if not data["stats"].has(key) or not _whole(data["stats"][key]):
			return "Invalid statistic: " + key
	if seen.size() > data["stats"]["sorties"]:
		return "Cleared sectors exceed completed sorties."
	if data["stats"]["guardians"] > data["stats"]["enemies"]:
		return "Guardian defeats exceed total enemy defeats."
	if data["primary_level"] > 2 or data["shield_level"] > 2 or data["heat_sink_level"] > 2 or data["hull_armor_level"] > 2 or data["sortie_id"] < 1 or data["settled_sortie_id"] > data["sortie_id"]:
		return "Save progression is out of range."
	if data["best_streak"] < data["combo_kills"] or data["combo_bonus_credits"] > data["earned"]:
		return "Invalid combat streak or bonus totals."
	if data["mineral_credits"] > data["earned"] or data["stats"]["chain_rocks"] > data["stats"]["asteroids"]:
		return "Invalid mining reward totals."
	if data["sortie_start_shots"] > data["stats"]["shots"] or data["sortie_start_hits"] > data["stats"]["hits"] or data["accuracy_bonus_credits"] > data["earned"] or data["stats"]["pirates"] > data["stats"]["enemies"]:
		return "Invalid sortie or encounter totals."
	if not data.has("debrief") or not data["debrief"] is Dictionary:
		return "Missing sortie debrief."
	if not data["debrief"].has("rescue"):
		data["debrief"]["rescue"] = 0
	for key: String in debrief:
		if not data["debrief"].has(key) or not _whole(data["debrief"][key]):
			return "Invalid sortie debrief: " + key
	# Old debriefs retain the credits already awarded before the rebalance.
	var award := int(data.debrief.rescue)
	var final_award: bool = award in [FINAL_RESCUE_PAY, 20000] and seen.size() == SectorCatalog.AVAILABLE.size() \
		and data.required_sectors == SectorCatalog.AVAILABLE and data.last_result == "completed" and data.phase == "market"
	if award > data.earned or (award > FIRST_RESCUE_MINIMUM and award not in [RESCUE_PAY, 5000] and not final_award):
		return "Invalid first rescue award."
	if int(data["debrief"]["completion"]) not in [0, 350] or data["debrief"]["hull"] > (150 if source_schema < 12 else 290) or data["debrief"]["accuracy"] > 200 or data["debrief"]["accuracy"] > data["accuracy_bonus_credits"]:
		return "Invalid debrief rewards."
	if data["phase"] == "market" and data["combo_kills"] != 0:
		return "A docked campaign cannot have an active combat streak."
	var owned: Dictionary = {"concussion": data["secondary"], "swarm": data["swarm_launcher"], "emp": data["emp_launcher"]}
	var has_secondary: bool = data["secondary"] or data["swarm_launcher"] or data["emp_launcher"]
	if data["flares"] > FLARE_CAPACITY or (not data["countermeasures"] and data["flares"] != 0):
		return "Invalid countermeasure inventory."
	if (has_secondary and not owned[data["selected_secondary"]]) or (not has_secondary and data["selected_secondary"] != "concussion"):
		return "Selected secondary station is not installed."
	var saved_ship: String = data["ship"]
	if saved_ship.is_empty():
		if data["phase"] != "market" or data["ammo"] != 0 or has_secondary or data["countermeasures"] or data["tractor"] or data["primary_level"] != 0 or data["shield_level"] != 0 or data["heat_sink_level"] != 0 or data["hull_armor_level"] != 0 or data["hull"] != 0 or data["shields"] != 0:
			return "Invalid ejection recovery state."
	else:
		if data["hull"] > float(SHIPS[saved_ship]["hull"]) + float(data["hull_armor_level"]) * 25.0 or data["shields"] > float(SHIPS[saved_ship]["shield"]) + float(data["shield_level"]) * 25.0 or data["ammo"] > SHIPS[saved_ship]["ammo"]:
			return "Equipment exceeds this ship's capacity."
		if not has_secondary and data["ammo"] != 0:
			return "Ammo without a secondary launcher."
		if data["phase"] != "market" and data["hull"] <= 0:
			return "Destroyed ship outside recovery."
	phase = data["phase"]
	sector = data["sector"]
	sky_quarter = int(data["sky_quarter"])
	headlight = data["headlight"]
	cleared_sectors.assign(seen)
	required_sectors.assign(data["required_sectors"])
	replays_unlocked = data["replays_unlocked"]
	ship = saved_ship
	parked_ships.clear()
	if data.has("parked_ships"):
		if not data.parked_ships is Array:
			return "Invalid hangar."
		for id in data.parked_ships:
			if not id is String or not SHIPS.has(id) or id in [saved_ship, "emergency"] or parked_ships.has(id):
				return "Invalid parked hull."
			parked_ships.append(id)
	elif data.stats.ejections == 0:
		# Earlier saves recorded purchases but not which hull was lost in an ejection.
		for id in receipts:
			if SHIPS.has(id) and id not in [saved_ship, "emergency"] and receipts[id] > 0:
				parked_ships.append(id)
		if saved_ship != "rook" and not parked_ships.has("rook"):
			parked_ships.append("rook")
	purchase_counts.clear()
	for item in receipts:
		purchase_counts[item] = int(receipts[item])
	last_result = data["last_result"]
	power_mode = data["power_mode"]
	for key in ["credits", "earned", "spent", "primary_level", "shield_level", "heat_sink_level", "hull_armor_level", "ammo", "flares", "sortie_id", "settled_sortie_id", "combo_kills", "best_streak", "combat_score", "combo_bonus_credits", "mineral_credits", "sortie_start_shots", "sortie_start_hits", "accuracy_bonus_credits"]:
		set(key, int(data[key]))
	for key: String in debrief:
		debrief[key] = int(data["debrief"][key])
	secondary = data["secondary"]
	swarm_launcher = data["swarm_launcher"]
	emp_launcher = data["emp_launcher"]
	selected_secondary = data["selected_secondary"]
	countermeasures = data["countermeasures"]
	assisted = data["assisted"]
	tractor = data["tractor"]
	hull = float(data["hull"])
	shields = float(data["shields"])
	for key: String in stats:
		stats[key] = int(data["stats"][key])
	if not CampaignHonors.valid_operation_id(data.get("operation_id")):
		return "Invalid campaign operation identity."
	for key in ["damage_history_complete", "tour_damage_complete"]:
		if not data.has(key) or not data[key] is bool:
			return "Invalid damage tracking flag."
	if not data.has("tour_best_streak") or not _whole(data["tour_best_streak"]) or data["tour_best_streak"] > best_streak or data["tour_best_streak"] < combo_kills:
		return "Invalid tour best streak."
	if not data.has("hull_damage") or not (data["hull_damage"] is int or data["hull_damage"] is float) or not is_finite(float(data["hull_damage"])) or data["hull_damage"] < 0 or data["hull_damage"] > 1000000000:
		return "Invalid cumulative hull damage."
	operation_id = data["operation_id"]
	tour = int(data["tour"])
	tour_best_streak = int(data["tour_best_streak"])
	hull_damage = float(data["hull_damage"])
	damage_history_complete = data["damage_history_complete"]
	tour_damage_complete = data["tour_damage_complete"]
	if not data.has("tour_start") or not data["tour_start"] is Dictionary:
		return "Missing tour baseline."
	tour_start = data["tour_start"].duplicate(true)
	if tour == 1 and not tour_start.is_empty():
		return "The first tour cannot have an earlier tour baseline."
	if tour > 1:
		var baseline_error: String = CampaignHonors.validate_metrics(tour_start)
		if not baseline_error.is_empty():
			return baseline_error
		tour_start = CampaignHonors.normalized_metrics(tour_start)
		if not replays_unlocked or tour_start["sorties"] < (tour - 1) * 4:
			return "Later tours require completed earlier tours and retained replay access."
		for key: String in tour_start:
			if not totals().has(key) or tour_start[key] > totals()[key]:
				return "Tour baseline exceeds lifetime totals."
	var totals_error: String = CampaignHonors.validate_metrics(tour_totals())
	if not totals_error.is_empty():
		return totals_error
	if seen.size() > tour_totals()["sorties"]:
		return "Tour clears exceed successful sorties in this tour."
	if not data.has("tour_result") or not data["tour_result"] is Dictionary:
		return "Missing campaign completion state."
	tour_result = data["tour_result"].duplicate(true)
	if not tour_result.is_empty():
		var result_error: String = CampaignHonors.validate_record(tour_result)
		if not result_error.is_empty():
			return result_error
		tour_result = CampaignHonors.normalized_record(tour_result)
		if phase != "market" or not tour_complete() or CampaignHonors.record_sectors(tour_result) != required_sectors or tour_result["operation_id"] != operation_id or tour_result["tour"] != tour:
			return "Completed tour does not match the campaign checkpoint."
		# Older saves can carry extra decimals. Leave the original record intact.
		var frozen: Dictionary = tour_result["totals"].duplicate()
		frozen["hull_damage"] = _recorded_damage(frozen["hull_damage"])
		if frozen != tour_totals() or tour_result["lifetime"] != totals() or tour_result["assisted"] != assisted or tour_result["damage_complete"] != tour_damage_complete or tour_result["lifetime_damage_complete"] != damage_history_complete:
			return "Completed tour statistics do not match the frozen result."
		for key: String in tour_result["loadout"]:
			if tour_result["loadout"][key] != get(key):
				return "Completed tour loadout does not match the frozen result."
	elif source_schema < 11 and phase == "market" and tour_complete() and not ship.is_empty():
		_seal_tour()
	elif required_sectors == SectorCatalog.LEGACY:
		return "Only a completed legacy tour may retain four-world requirements."
	elif phase == "market" and tour_complete() and not ship.is_empty():
		return "A completed campaign is missing its final result."
	voyage = Voyage.new()
	if source_schema < 14:
		# Keep the hardware, health and frozen scores of touring pilots.
		# The original route returns to Astra when their current sortie ends.
		voyage.enabled = true
		legacy_deflector = not ship.is_empty()
		autopilot = false
		for id: int in Atlas.RESCUES:
			if Atlas.RESCUES[id] in cleared_sectors:
				voyage.reveal(id)
		voyage.intel(self)
	else:
		if not data.get("autopilot") is bool or not data.get("legacy_deflector") is bool:
			return "Invalid equipment record."
		autopilot = data.autopilot
		legacy_deflector = data.legacy_deflector
		if source_schema == 14 and data.get("voyage") is Dictionary and not data.voyage.is_empty():
			# Every existing voyage began with a ship, including pilots
			# currently in a pod or halfway through a kitchen shift.
			data.voyage.work = voyage.work.to_dict()
		var error := voyage.restore(data.get("voyage"), self)
		if not error.is_empty():
			return error
		if last_result == "relief" and (voyage.sunday == null or not voyage.sunday.lesson_done or phase != "market" \
				or not stats.sorties or debrief.rescue != 0 or settled_sortie_id != sortie_id):
			return "Invalid Sunday flight result."
		if shields > shield_capacity() or (ship.is_empty() and (autopilot or legacy_deflector)):
			return "Missing ship or deflector."
	return ""

static func _whole(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and float(value) >= 0 and float(value) <= 1000000000 and floor(float(value)) == float(value)
