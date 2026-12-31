extends RefCounted
## Jo's launch carries the order. The only reserved tonne on Kit's ship is
## for the named survivor, never a tradeable "capsule" or sealed shipment.
const Atlas := preload("res://scripts/star_atlas.gd")
const LOADS := {"ignis":"silk", "cryo":"water", "vespera":"grain", "xylo":"alloy", "thalassa":"meds", "kharon":"machinery"}
const CALLS := {
	"ignis": [53, "Dr. Ember", "Battery first. We'll cross in the gap between pours."],
	"cryo": [54, "Dr. Neve", "First wing's chasing you. Turn back. Here comes the second."],
	"vespera": [55, "Dr. Lumen", "Three windows. Two. One. Hold fire for the baker."],
	"xylo": [56, "Dr. Sorrel", "Two engines. One's under the canopy. Take the cut."],
	"thalassa": [57, "Dr. Brine", "Missiles high. We'll stay low. Meet us behind the swell."],
	"kharon": [58, "Dr. Sirocco", "I've got water for ten more strokes. Clear that strip."]
}
const BRIEFS := {
	"ignis":"Silence the foundry battery, then screen the burns-ward crew between pours.",
	"cryo":"Draw the first wing out. Turn back for the second before the sterile water fill.",
	"vespera":"Watch the friendly lane. Let the baker cross without firing through the launch.",
	"xylo":"Take the sheltered cut. Keep the raiders off the boat bringing bridge plates.",
	"thalassa":"Intercept the high missiles, then rejoin the clinic launch below the swell.",
	"kharon":"Clear the strip for the pump crew. Ten strokes is a warning, not a deadline."
}
const ADVANCE := 60
const WATCH_FEE := 90
const WATCHES := ["Quiet watch", "Rush freight", "Escort"]
const RADIO := {
	9: ["Mara Quill", "They let us deliver the medicine. Then they waited for you to turn around."],
	11: ["Penny", "Union drill, Kit. Cover her turn. I'll keep the pod in sight."],
	13: ["Penny", "There's the turn from our photograph. Raiders coming up behind the cutter."],
	25: ["Penny", "Shields down. Break away."],
	26: ["Gant", "Stay under my wing, Jo. I'll draw them off!"],
	27: ["Penny", "One survivor. One tonne. Kit, who's making the pickup?"],
	28: ["Jo", "I've got their eyes. Come back on my left!"],
	29: ["Jo", "Cargo secure. Harlan, quit kicking the soup tins."],
	32: ["Penny", "Captain. We appear to be making a living."],
	71: ["Jo", "Rill paid for the boats. Nell found the hours. Sol found the wages. I need a wingmate."],
	72: ["Penny", "All six routes in service. Relief captain, Kit Mercer."]
}
const POD_OFFSET := Vector2(3.5, 1.)
const RENDEZVOUS := Vector2(-3., .5)
const RADIUS := 2.35
const HOLD := 1.25
enum Phase { TRIALS, UNLOADED, CHOICE, RESCUE, CLINIC, COMPLETE }

var crews: Array[String] = []
var advances: Array[String] = []
var phase := Phase.TRIALS
var role := ""
var patient := ""
var covered := false
var screening := false
var watch := false
var watches := 0
var statement := {}

static func lesson(board) -> int:
	if board.lessons.is_empty():
		return -1
	return board.navy if board.navy in board.lessons else board.lessons.back()

func locked() -> bool:
	return phase in [Phase.UNLOADED, Phase.CHOICE, Phase.RESCUE, Phase.CLINIC]

func kit_bay() -> bool:
	return role == "pod" and phase in [Phase.RESCUE, Phase.CLINIC]

func eligibility(v, ship: String) -> String:
	if not v.scoops:
		return "Fit cargo scoops to take the pod. A tractor is not enough."
	if v.free_hold(ship) < 1:
		return "A personal pickup needs one free tonne. Jo has room."
	return ""

func select_run(route, sector: String) -> String:
	if phase != Phase.TRIALS or (not sector.is_empty() and (sector not in LOADS or sector in crews or sector == route.pin)):
		return "Choose an unsigned crew."
	route.pin = sector
	return ""

func accept(pilot, action: String) -> String:
	var v = pilot.voyage
	var route = v.sunday
	var sector: String = v.here().story
	if action == "signal":
		if phase != Phase.UNLOADED or sector != route.pin:
			return "Jo must unload the return order first."
		phase = Phase.CHOICE
		v.message = "Gant turned across the gunship's nose. His cutter is down. One pod, one survivor."
		return ""
	if action == "clinic":
		if phase != Phase.CLINIC or sector != route.pin or patient.is_empty() or not covered or crews.size() != 5:
			return "The clinic needs both the launch and its survivor."
		crews.append(route.pin)
		route.pin = ""
		statement = {"port":sector, "carrier":patient, "role":role, "standby":1, "fee":ADVANCE * crews.size()}
		role = ""
		patient = ""
		phase = Phase.COMPLETE
		pilot.reward(1)
		v.message = "Clinic transfer confirmed. RELIEF CAPTAIN / KIT MERCER. Standby, Tuesday: +1 CR."
		return ""
	if action in ["pod", "guns"]:
		if phase != Phase.CHOICE or sector != route.pin or crews.size() != 5:
			return "No open distress call here."
		var why := eligibility(v, pilot.ship)
		if action == "pod" and not why.is_empty():
			return why
		phase = Phase.RESCUE
		role = action
	elif action == "watch":
		if phase != Phase.COMPLETE or watch or sector not in crews:
			return "Report to one of the six original ports for a new watch."
		watch = true
		route.pin = sector
	else:
		return "Unknown Sunday Line order."
	return ""

func launch(pilot, sector: String) -> void:
	covered = false
	screening = false
	if phase == Phase.TRIALS and sector not in advances:
		advances.append(sector)
		pilot.reward(ADVANCE)

func pickup(pilot) -> void:
	if phase == Phase.RESCUE and patient.is_empty():
		if role == "guns" and screening:
			patient = "Jo"
		elif role == "pod" and pilot.voyage.scoops and pilot.voyage.free_hold(pilot.ship) >= 0:
			patient = "Kit"

func land(pilot, route) -> String:
	var sector: String = route.pin
	if not covered:
		return "Screen lost. Retry the same assignment."
	if watch:
		watch = false
		watches += 1
		route.pin = ""
		pilot.reward(WATCH_FEE)
		return "Sunday watch complete. Readiness paid: +%d CR." % WATCH_FEE
	if phase == Phase.RESCUE:
		phase = Phase.CLINIC
		return "Crew safe. %s has Gant. Confirm the handover at Trade > Release Gant to clinic." % patient
	if crews.size() == 5:
		phase = Phase.UNLOADED
		return "Supper served. Return order unloaded. JO / BAY FREE / 1 t. Check the distress recorder."
	crews.append(sector)
	route.pin = ""
	return "%s signed. %d / 6 crews ready." % [SectorCatalog.name_for(sector), crews.size()]

func lost(route) -> void:
	covered = false
	screening = false
	patient = ""
	role = ""
	if phase == Phase.RESCUE:
		phase = Phase.CHOICE
	elif not locked():
		route.pin = ""
		watch = false

func instruction(route) -> String:
	if watch:
		return "%s / +%d CR on safe return." % [WATCHES[watches % WATCHES.size()], WATCH_FEE]
	match phase:
		Phase.UNLOADED: return "Jo has unloaded the order. Her empty bay can carry one survivor."
		Phase.CHOICE: return "One survivor. One tonne. Kit, who's making the pickup?"
		Phase.RESCUE: return "Cross the pod beacon, then cover Jo." if role == "pod" else "Jo: Unsafe. Break the lock so I can collect Gant."
		Phase.CLINIC: return "Crew safe. Transfer Gant from %s's ship to the clinic under Trade." % patient
		Phase.COMPLETE: return "Six launches in service. Relief Captain Kit Mercer. A paid watch is available at any signed port."
	if route.pin.is_empty():
		return "Choose an unsigned crew. The kitchen flies the cargo. Kit provides cover."
	return "%s / %s" % [SectorCatalog.name_for(route.pin), BRIEFS[route.pin]]

func to_dict() -> Dictionary:
	return {"crews":crews.duplicate(), "advances":advances.duplicate(), "phase":phase, "role":role,
		"patient":patient, "covered":covered, "screening":screening, "watch":watch,
		"watches":watches, "statement":statement.duplicate()}

func restore(data: Variant, v, pilot, route) -> String:
	if not data is Dictionary or not data.get("crews") is Array or not data.get("advances") is Array \
			or not v._whole(data.get("phase"), Phase.COMPLETE) or data.get("role") not in ["", "guns", "pod"] \
			or data.get("patient") not in ["", "Kit", "Jo"] or not data.get("covered") is bool \
			or not data.get("screening") is bool or not data.get("watch") is bool \
			or not v._whole(data.get("watches"), 1000000) or not data.get("statement") is Dictionary:
		return "Invalid Sunday Line record."
	for id in data.advances:
		if not id is String or id not in LOADS or id in advances:
			return "Invalid watch advance."
		advances.append(id)
	for id in data.crews:
		if not id is String or id not in advances or id in crews:
			return "Invalid crew signature."
		crews.append(id)
	phase = int(data.phase)
	role = data.role
	patient = data.patient
	covered = data.covered
	screening = data.screening
	watch = data.watch
	watches = int(data.watches)
	statement = data.statement.duplicate()
	if (not route.pin.is_empty() and route.pin not in LOADS) or (route.flying and route.pin not in advances) \
			or (locked() and (crews.size() != 5 or route.pin not in advances or v.here().story != route.pin)) \
			or (phase != Phase.COMPLETE and (crews.size() >= 6 or route.pin in crews or not statement.is_empty() or watch or watches)):
		return "Invalid Sunday Line progress."
	if (phase == Phase.RESCUE) != (route.flying and locked()) or (phase in [Phase.RESCUE, Phase.CLINIC]) != (role != "") \
			or (not patient.is_empty() and (role.is_empty() or patient != ("Kit" if role == "pod" else "Jo"))) \
			or (kit_bay() and (not v.scoops or v.free_hold(pilot.ship) < 0)) \
			or (phase == Phase.CLINIC and (patient.is_empty() or not covered)) \
			or (phase == Phase.RESCUE and (pilot.phase not in ["orbit", "docking"] or (covered and patient.is_empty()))):
		return "Invalid Sunday Line custody."
	if route.flying and pilot.phase == "docking" and not covered:
		return "Launch did not reach the rendezvous."
	if phase == Phase.COMPLETE:
		if crews.size() != 6 or statement.get("port") != crews.back() or statement.get("role") not in ["guns", "pod"] \
				or statement.get("carrier") != ("Kit" if statement.role == "pod" else "Jo") or statement.get("standby") != 1 \
				or statement.get("fee") != 6 * ADVANCE or route.flying != watch or watch != (route.pin != ""):
			return "Invalid final statement."
		statement.fee = int(statement.fee)
		statement.standby = int(statement.standby)
	if pilot.stats.sorties < 18 + crews.size() + watches or pilot.earned < advances.size() * ADVANCE + watches * WATCH_FEE + int(phase == Phase.COMPLETE):
		return "Missing paid flight history."
	return ""
