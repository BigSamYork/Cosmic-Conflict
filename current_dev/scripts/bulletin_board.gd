extends RefCounted
## Long-distance contracts and naval service records. Time is measured in
## flight seconds, including the simulated transit duration of each jump.
const Atlas := preload("res://scripts/star_atlas.gd")
const Sites := preload("res://scripts/planet_sites.gd")
const Relay := preload("res://scripts/relay_quests.gd")
const CIVIL := ["bulk", "parcel", "passenger", "bounty", "assassin"]
const NAVAL := ["dispatch", "patrol", "defense", "recon", "strike"]
const ENCOUNTERS := {"bounty": "fugitive", "assassin": "assassin", "patrol": "patrol", "defense": "defense"}
const JOBS := {
	"bulk": "Freight haul", "parcel": "Express parcel", "passenger": "Passenger charter",
	"bounty": "Kill warrant", "assassin": "Covert hit", "dispatch": "Naval dispatch",
	"patrol": "Combat patrol", "defense": "Station escort", "recon": "Reconnaissance", "strike": "Base strike"
}
const RANKS := ["Civilian", "Cadet", "Ensign", "Lieutenant", "Commander", "Captain"]
const THRESHOLDS := [0, 1, 2, 4, 7, 11]
const HANDLES := ["Glass Finch", "Moth", "Rafter", "Violet Arc", "Widow", "Static", "Blue Salt", "Grackle", "Sunblind", "Kestrel", "Mica", "Fiddler"]
const FAMILY := ["Dax", "Lao", "Wren", "Kilroy", "Solis", "Kade", "Novik", "Reyes", "Thorpe", "Park", "Sato", "Okafor"]
const PASSENGERS := ["refugees", "a survey scientist", "a fugitive VIP"]
const FREIGHT := ["grain", "machine tools", "medical supplies", "fusion cells"]
var service: Array[int] = [0, 0]
var lessons: Array[int] = []
var navy := -1
var elapsed := 0.0
var started := 0.0
var active: Dictionary = {}
var observed := false
var tracked := false
var returning := false
var completed := 0
var chapter := 0
var failed := 0
var traffic := 0

static func name_for(id: int, number: int) -> String:
	return "%s %s" % [HANDLES[Atlas.roll(id, 501 + number, HANDLES.size())], FAMILY[Atlas.roll(id, 507 + number, FAMILY.size())]]

static func clock(seconds: float) -> String:
	var s := maxi(0, ceili(seconds))
	return "%02d:%02d:%02d" % [s / 3600, (s / 60) % 60, s % 60]

# Retain the earned rank in each service history. Only navy grants access.
func rank(fleet: int) -> int:
	if fleet not in [0, 1]:
		return 0
	for r in range(5, 0, -1):
		if service[fleet] >= THRESHOLDS[r]:
			return r
	return 0

func remaining() -> float:
	return 0.0 if active.is_empty() else started + active.limit - elapsed

func has_permit(id: int) -> bool:
	return not Atlas.restricted(id) or (navy == Atlas.faction(id) and rank(navy) >= permit_rank(id))

static func permit_rank(id: int) -> int:
	return 4 if id in [Atlas.SOL, Atlas.ACHENAR] else 3

func _at_office(v) -> bool:
	return v.enabled and v.work.registered and v.run.is_empty()

func _transfer_notice() -> String:
	return "Resign from %s at a naval office before joining another navy." % Atlas.FACTIONS[navy]

func enlist(v, fleet: int) -> String:
	if not _at_office(v):
		return "Dock at a station as a registered pilot to enlist."
	if navy >= 0:
		return "Already serving in that navy." if navy == fleet else _transfer_notice()
	if fleet not in [0, 1] or Atlas.faction(v.system_id) != fleet:
		return "Enlist in a home port of the navy you want to join."
	if not active.is_empty() or not v.contract.is_empty():
		return "Finish or abandon your current contract before enlisting."
	navy = fleet
	service[fleet] = maxi(1, service[fleet])
	v.reveal(Atlas.SOL if fleet == 0 else Atlas.ACHENAR)
	v.message = "%s service recorded. You hold the rank of %s." % [Atlas.FACTIONS[fleet], RANKS[rank(fleet)]]
	return ""

func resign(v) -> String:
	if not _at_office(v):
		return "Dock at a station as a registered pilot to resign."
	if navy < 0:
		return "You hold no naval commission."
	if active.get("kind") in NAVAL:
		return "Finish or abandon your naval assignment before resigning."
	v.message = "Resigned from %s. Reenlist to return as %s." % [Atlas.FACTIONS[navy], RANKS[rank(navy)]]
	navy = -1
	return ""

func friction(id: int) -> bool:
	var fleet := Atlas.faction(id)
	return fleet in [0, 1] and navy == 1 - fleet and rank(navy) >= 3 and (Atlas.law(id) != "Free port" or Atlas.roll(id, 401, 3) == 0)

static func terms(origin: int, number: int, kind: String) -> Dictionary:
	if kind not in JOBS:
		return {}
	var index := JOBS.keys().find(kind)
	var serial := Atlas.roll(origin, 610 + number * 32 + index, 1000000)
	var fleet := Atlas.faction(origin) if kind in NAVAL else -1
	if fleet >= 2:
		return {}
	var candidates := Atlas.nearby(origin, 14.0 if kind in NAVAL else 9.6)
	for i in candidates.size():
		var id: int = candidates[(i + serial) % candidates.size()]
		if Atlas.tier_between(origin, id) != 0 or Atlas.restricted(id) or Atlas.siege(id):
			continue
		var d := Atlas.distance(origin, id)
		if kind == "dispatch" and Atlas.faction(id) != fleet:
			continue
		if kind in ["recon", "strike"] and Atlas.faction(id) == fleet:
			continue
		if kind in ["parcel", "assassin"] and d > 7.0:
			continue
		if kind == "bulk" and d < 5.4:
			continue
		var planet := 0
		if kind in ["recon", "strike"]:
			planet = -1
			for p in Atlas.planet_count(id):
				if Atlas.planet(id, p).landable:
					planet = p
					break
			if planet < 0:
				continue
		var passengers := serial % 3
		var cabins: int = [2, 1, 1][passengers] if kind == "passenger" else 0
		var tons := (6 + serial % 13) if kind == "bulk" else 1 if kind == "parcel" else 0
		var hunted := (kind == "passenger" and passengers == 2) or (kind in ["parcel", "dispatch"] and serial % 3 != 0)
		var hazard := int(hunted) + int(Atlas.law(id) == "Pirates")
		var pay := int([110, 65, 85, 180, 565, 90, 215, 260, 340, 610][index]) + 14 * tons + ceili(d * 9) + 110 * hazard
		if kind in ["recon", "strike"]:
			pay *= 5
		var limit := int([440, 235, 400, 500, 480, 410, 540, 560, 1100, 1000][index]) + ceili(d * 5)
		return {"kind": kind, "source": origin, "serial": number, "target": id, "planet": planet,
			"site": (serial % 3) if kind in ["recon", "strike"] else -1, "pay": pay, "limit": limit,
			"fleet": fleet, "tons": tons, "cabins": cabins, "hunted": hunted, "contact": name_for(id, number),
			"manifest": PASSENGERS[passengers] if cabins else FREIGHT[serial % FREIGHT.size()],
			"launch": 60 + serial % 80, "obscured": (serial % 2 == 1)}
	return {}

func requirement(v, job: Dictionary) -> String:
	if job.is_empty():
		return "No posting here."
	if job.fleet != -1 and navy != job.fleet:
		return _transfer_notice() if navy >= 0 else "Enlist at this station first."
	if job.kind == "recon" and not v.camera:
		return "Fit a survey camera under Ship > Equipment."
	if job.kind == "strike" and rank(navy) < 3:
		return "Nuclear ordnance requires the rank of Lieutenant."
	if job.kind == "assassin" and job.obscured and not v.analyzer:
		return "An encrypted jump cloud requires a cloud analyzer."
	if job.cabins > v.cabins:
		return "Fit %d passenger cabin(s) first." % job.cabins
	return ""

func offer(origin: int, kind: String) -> Dictionary:
	return Relay.posting(origin, chapter, 0) if kind == "relay" else terms(origin, completed + failed, kind)

func sign(pilot, kind: String) -> String:
	var v = pilot.voyage
	if not v.ready(pilot) or not active.is_empty() or not v.contract.is_empty():
		return "Finish the current job before signing another."
	var posting := offer(v.system_id, kind)
	var error := requirement(v, posting)
	if not error.is_empty():
		return error
	if posting.tons > v.free_hold(pilot.ship):
		return "This client requires %d t of free cargo space." % posting.tons
	if posting.tons > 0:
		v.add_cargo(pilot.ship, "freight", posting.tons)
	active = posting
	started = elapsed
	observed = false
	returning = false
	tracked = kind != "assassin"
	if tracked:
		v.reveal(active.target)
		v.waypoint = active.target
	else:
		v.waypoint = -1
	v.message = "%s signed. Deadline %s station time." % [title(active), clock(started + active.limit)]
	return ""

func target() -> int:
	if active.is_empty():
		return -1
	return active.source if returning or not tracked else active.target

func inspect_departures(v) -> String:
	if active.get("kind") != "assassin" or v.system_id != active.source or tracked:
		return "No departure to trace at this port."
	if not observed:
		observed = true
		v.message = "%s cleared to depart at %s." % [active.contact, clock(started + active.launch)]
	elif elapsed < started + active.launch:
		elapsed = started + active.launch
		v.message = "The target has jumped. A fading hyperspace cloud remains."
	elif elapsed > started + active.launch + 120:
		cancel(v, "Jump trace lost.")
	elif active.obscured and not v.analyzer:
		return "Encrypted trace. Fit a cloud analyzer."
	else:
		tracked = true
		v.reveal(active.target)
		v.waypoint = active.target
		v.message = "Jump trace resolved. %s is heading to %s." % [active.contact, Atlas.name_for(active.target)]
	return ""

static func title(job: Dictionary) -> String:
	return Relay.title(job) if job.kind == "relay" else JOBS[job.kind]

func describe(job: Dictionary) -> String:
	if job.is_empty():
		return "No local posting."
	if job.kind == "relay":
		return Relay.describe(job)
	var place := Atlas.name_for(job.target)
	var tracking := not active.is_empty() and job == active
	if tracking and returning:
		return "Intelligence secured. Return to %s for debriefing." % Atlas.name_for(job.source)
	match job.kind:
		"bulk": return "Deliver %d t of sealed %s to %s. Fixed fee on arrival." % [job.tons, job.manifest, place]
		"parcel": return "Take a sealed 1 t parcel to %s as a priority shipment." % place
		"passenger": return "Carry %s to %s. Reserve %d cabin(s)." % [job.manifest, place, job.cabins]
		"bounty": return "Warrant for %s. Intercept the fugitive in %s. This posting authorizes a kill." % [job.contact, place]
		"assassin":
			if tracking and tracked:
				return "Intercept %s and their heavy escorts in %s." % [job.contact, place]
			if tracking and observed:
				return "%s jumps at %s. Trace the cloud within 120 s of departure." % [job.contact, clock(started + job.launch)]
			return "Eliminate %s. Investigate the departure log and follow their jump. %s" % [job.contact, "Encrypted cloud." if job.obscured else "Open transponder."]
		"dispatch": return "Transfer classified naval intelligence to the base at %s." % place
		"patrol": return "Patrol the approach to %s and destroy the hostile wing." % place
		"defense": return "Defend the station supply ship at %s. Keep the transport alive." % place
		"recon", "strike":
			var world := Atlas.planet(job.target, job.planet)
			var action := "Photograph" if job.kind == "recon" else "Deliver a nuclear strike on"
			return "%s the installation at %s on %s. Return to %s." % [action, Sites.site_name(world, job.site), world.name, Atlas.name_for(job.source)]
	return ""

func requested_encounter(id: int) -> String:
	if target() != id or not tracked:
		return ""
	if active.kind == "relay":
		return active.task if active.task in Relay.COMBAT else ""
	return ENCOUNTERS.get(active.kind, "")

func at_site(id: int, orbit: int) -> bool:
	return active.get("kind") in ["recon", "strike"] and not returning and active.target == id and active.planet == orbit

func cancel(v, reason: String) -> void:
	if active.is_empty():
		return
	v.cargo.erase("freight")
	if v.waypoint == target():
		v.waypoint = -1
	v.change_standing(Atlas.faction(active.source), -1)
	failed += 1
	active = {}
	observed = false
	tracked = false
	returning = false
	v.message = reason + " Contract void."

func settle(pilot, cleared := "", site := -1) -> void:
	var v = pilot.voyage
	if active.is_empty():
		return
	if remaining() <= 0:
		cancel(v, "Deadline missed.")
		return
	if v.system_id != target() or not tracked:
		return
	var encounter := requested_encounter(v.system_id)
	if not encounter.is_empty() and cleared != encounter:
		return
	if cleared == "defense" and v.defense_damage >= 100:
		cancel(v, "Supply ship lost.")
		return
	if active.kind == "relay":
		if active.site >= 0 and (site != active.site or v.orbit != active.planet):
			return
		if active.task in ["scrap", "meds", "ore"] and not v.remove_cargo(active.task, 2):
			return
		if active.leg + 1 < active.route.size():
			active = Relay.posting(active.source, chapter, active.leg + 1)
			v.reveal(active.target)
			v.waypoint = active.target
			v.message = "Leg complete. Next stop is %s. Open Jobs for orders." % Atlas.name_for(active.target)
			return
		chapter += 1
	elif active.site >= 0 and not returning:
		if site != active.site or not at_site(v.system_id, v.orbit):
			return
		returning = true
		v.waypoint = active.source
		v.message = "Mission data secured. Report to %s." % Atlas.name_for(active.source)
		return
	if active.tons and not v.remove_cargo("freight", active.tons):
		return
	pilot.reward(active.pay)
	var summary := "%s complete. +%d CR. " % [title(active), active.pay]
	if active.kind == "relay":
		if chapter < Relay.STORY.size():
			summary += "Next in Jobs · %s. " % Relay.STORY[chapter][0]
		else:
			summary += "The Long Signal is live. All twelve relays are broadcasting. "
	var fleet: int = active.fleet
	if fleet >= 0:
		var prior := rank(fleet)
		service[fleet] += 1
		if (fleet == 0 and active.kind == "defense") or (fleet == 1 and active.kind == "recon"):
			lessons.erase(fleet)
			lessons.append(fleet)
		v.change_standing(fleet, 1)
		if rank(fleet) > prior:
			v.change_standing(1 - fleet, -1)
			summary += "Promoted to %s. " % RANKS[rank(fleet)]
	else:
		v.change_standing(Atlas.faction(active.source), 1)
	completed += 1
	if v.waypoint == target():
		v.waypoint = -1
	active = {}
	observed = false
	tracked = false
	returning = false
	v.message = summary + v.intel(pilot)

func to_dict() -> Dictionary:
	return {"service": service.duplicate(), "lessons": lessons.duplicate(), "navy": navy, "elapsed": elapsed, "started": started,
		"observed": observed, "tracked": tracked, "returning": returning, "completed": completed, "failed": failed,
		"traffic": traffic, "source": active.get("source", -1), "kind": active.get("kind", ""),
		"pay": active.get("pay", 0), "chapter": chapter, "leg": active.get("leg", 0)}

static func _number(value: Variant, limit: int, whole := true) -> bool:
	return (value is float or value is int) and is_finite(value) and value >= 0 and value <= limit and (not whole or value == floorf(value))

func restore(data: Variant, v) -> bool:
	if not data is Dictionary or not data.get("service") is Array or data.service.size() != 2:
		return false
	for level in data.service:
		if not _number(level, 1000000000):
			return false
	service.assign(data.service)
	var learned: Variant = data.get("lessons", [])
	if not learned is Array or learned.size() > 2:
		return false
	lessons.clear()
	for fleet in learned:
		if not _number(fleet, 1) or int(fleet) in lessons or service[int(fleet)] == 0:
			return false
		lessons.append(int(fleet))
	if data.get("navy") not in [-1, 0, 1] and data.get("navy") not in [-1.0, 0.0, 1.0]:
		return false
	navy = int(data.navy)
	if navy >= 0 and rank(navy) == 0:
		return false
	for key in ["completed", "failed", "traffic"]:
		if not _number(data.get(key), 1000000000):
			return false
		set(key, int(data[key]))
	for key in ["elapsed", "started"]:
		if not _number(data.get(key), 1000000000, false):
			return false
		set(key, float(data[key]))
	for key in ["observed", "tracked", "returning"]:
		if not data.get(key) is bool:
			return false
		set(key, data[key])
	if started > elapsed or not data.get("kind") is String:
		return false
	if not _number(data.get("chapter", 0), mini(completed, Relay.STORY.size())) or not _number(data.get("leg", 0), 2):
		return false
	chapter = int(data.get("chapter", 0))
	if data.kind != "relay" and data.get("leg", 0) != 0:
		return false
	if data.kind == "":
		return not observed and not tracked and not returning
	if not _number(data.get("source"), Atlas.COUNT - 1) or not v.visited.has(int(data.source)):
		return false
	if data.kind == "relay":
		active = Relay.posting(int(data.source), chapter, int(data.get("leg", 0)))
		if active.is_empty() or observed or returning or not tracked:
			return false
		for i in active.leg:
			if not v.visited.has(active.route[i].target):
				return false
	else:
		active = terms(int(data.source), completed + failed, data.kind)
	if active.is_empty() or not v.contract.is_empty() or active.cabins > v.cabins or (active.fleet >= 0 and active.fleet != navy):
		return false
	# Older boards only saved the source and serial, at the original rate.
	if active.kind in ["recon", "strike"] and (not data.has("pay") or data.pay == active.pay / 5):
		active.pay /= 5
	if data.get("pay", active.pay) != active.pay:
		return false
	if active.kind == "strike" and rank(navy) < 3:
		return false
	if (returning and active.site < 0) or (not tracked and active.kind != "assassin") or (tracked and not v.known(active.target)):
		return false
	return true
