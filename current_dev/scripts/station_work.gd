extends RefCounted
## The station trusts a crew member with one new job at a time. A signed
## registration survives ejection. It is separate from faction standing.

const Atlas := preload("res://scripts/star_atlas.gd")
const JOBS := ["dishes", "tables", "hallway", "hangar"]
const LABELS := ["Wash dishes", "Bus tables", "Clean hallways", "Work the hangar", "Repair your Rook Scout"]
const POSTS := ["Galley", "Dining room", "Concourse", "Freight deck", "Rook repair"]
const TITLES := ["Kitchen hand", "Server", "Station porter", "Deckhand", "Cleared to fly"]
const BRIEFINGS := ["unknown", "server", "porter", "rigger", "dealer"]
const TASKS := ["plates stacked", "orders cleared", "bays cleaned", "loads secured"]
const RATES := [2, 2, 3, 6]
const STEP := 6
const SIGNATURE := 24
const CREW_PRICE := 60
const GROUNDED_HULL := 88.0
const TANK_FILL := 20
const RULES := {
	"dishes": preload("res://scripts/dish_wash.gd"),
	"tables": preload("res://scripts/cantina_shift_rules.gd"),
	"hallway": preload("res://scripts/hallway_rules.gd"),
	"hangar": preload("res://scripts/deckhand_rules.gd"),
}

# A bare CampaignState is also used by flight simulations and old saves.
var registered := true
var reputation := SIGNATURE
var grounded := false

func start(owned_rook := true) -> void:
	registered = false
	reputation = 0
	grounded = owned_rook

func clearance_item() -> String:
	return "repair" if grounded else "rook"

func post(i: int) -> String:
	return "Crew sale" if not grounded and i == JOBS.size() else POSTS[i]

func grade() -> int:
	return reputation / STEP

func title() -> String:
	if grounded and reputation == SIGNATURE:
		return "Repair approved"
	return "Pilot" if registered else ("Unknown" if reputation == 0 else TITLES[grade()])

func unlocked(kind: String) -> bool:
	var i := JOBS.find(kind)
	return i >= 0 and i <= grade()

func next_goal() -> int:
	return mini((grade() + 1) * STEP, SIGNATURE)

# All four jobs keep progress in the checkpoint. Partial tray deliveries
# still earn their single tip, but only cleared orders count for promotion.
func settle(kind: String, state: Dictionary, credits: int) -> String:
	var i := JOBS.find(kind)
	var completed := int(state.completed)
	var strikes := int(state.strikes)
	var result := "%d / 3 %s   ·   +%d CR" % [completed, TASKS[i], credits]
	if reputation == SIGNATURE:
		return result
	var previous := grade()
	if i != previous:
		return result + "   ·   Earn REP on the %s shift." % POSTS[previous].to_lower()
	if completed < 2:
		return result + "   ·   Finish at least two for reputation."
	var gain := mini(next_goal() - reputation, maxi(0, completed - strikes))
	if gain == 0:
		return result + "   ·   Too many mistakes for reputation."
	reputation += gain
	result += "   ·   +%d REP" % gain
	if grade() > previous:
		result += "   ·   %s unlocked" % post(grade())
	return result

func to_dict() -> Dictionary:
	var data := {"registered": registered, "reputation": reputation}
	if grounded:
		data.grounded = true
	return data

func restore(data: Variant, pilot, voyage) -> String:
	if not data is Dictionary or not data.get("registered") is bool or typeof(data.get("reputation")) not in [TYPE_INT, TYPE_FLOAT] \
			or not is_finite(data.reputation) or data.reputation < 0 or data.reputation > SIGNATURE or floorf(data.reputation) != data.reputation:
		return "Invalid station record."
	registered = data.registered
	reputation = int(data.reputation)
	if not data.get("grounded", false) is bool:
		return "Invalid grounding record."
	grounded = data.get("grounded", false)
	if grounded:
		if registered or pilot.ship != "rook" or pilot.hull != GROUNDED_HULL or pilot.shields or pilot.legacy_deflector \
				or pilot.primary_level or pilot.shield_level or pilot.heat_sink_level or pilot.hull_armor_level \
				or pilot.secondary or pilot.swarm_launcher or pilot.emp_launcher or pilot.countermeasures \
				or pilot.autopilot or pilot.tractor or pilot.headlight or voyage.hold_used() or voyage.fuel_pods \
				or voyage.stored_fuel or voyage.cabins or voyage.stored_cabins or voyage.board.navy != -1:
			return "Invalid grounded Rook."
		for fitting in voyage.FLAGS:
			if voyage.get(fitting):
				return "Unexpected fitting on grounded Rook."
	if registered:
		if pilot.ship.is_empty() and pilot.stats.ejections == 0:
			return "A recovery pod requires a prior ejection."
		return "" if reputation == SIGNATURE else "Incomplete pilot registration."
	var bonus: int = pilot.credits - pilot.earned
	if bonus < 0 or bonus % 1000 != 0 or (bonus > 0 and not pilot.assisted):
		return "Invalid station grant."
	var work_rep := maxi(0, reputation - 5 * (bonus / 1000))
	if (not grounded and not pilot.ship.is_empty()) or not pilot.parked_ships.is_empty() or not pilot.purchase_counts.is_empty() \
			or pilot.last_result != "new" or pilot.phase != "market" or pilot.tour != 1 or not pilot.cleared_sectors.is_empty() \
			or pilot.stats.ejections or pilot.stats.sorties or pilot.spent:
		return "Invalid station worker."
	if voyage.system_id != Atlas.HOME or voyage.orbit != 0 or voyage.jumps or voyage.drive or voyage.fuel \
			or voyage.jobs_done or not voyage.contract.is_empty() or not voyage.board.active.is_empty() \
			or work_rep > voyage.shift_count * 3 or pilot.earned > voyage.shift_count * (RATES.max() * 3):
		return "Invalid station work history."
	var wages_due := 0
	for i in JOBS.size():
		wages_due += clampi(work_rep - i * STEP, 0, STEP) * int(RATES[i])
	if pilot.earned < wages_due:
		return "Missing wages for station work."
	return ""
