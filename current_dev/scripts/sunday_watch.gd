extends RefCounted
## Ilex punches the voyage clock, which already excludes menus and transit films.
const Atlas := preload("res://scripts/star_atlas.gd")
const LOADS := {"ignis":"alloy", "cryo":"meds", "vespera":"grain", "xylo":"silk", "thalassa":"machinery", "kharon":"water"}
const BRIEFS := {
	"ignis": "Watch the pour cycle. Time your crossing for the gap between furnace vents.",
	"cryo": "The horizon is an ice wall. Stay high with the tender's wing light.",
	"vespera": "Clear the pirate wing. The public dial stays stopped through the fighting. Ilex keeps counting.",
	"xylo": "Watch Moth's two lights. When they blink, steer left to mark the channel.",
	"thalassa": "Keep the pump launch below the gunships. Descend into the sheltered band.",
	"kharon": "Mirage moves the decoys. Line up with the fixed pair of roof lamps."
}
const CALLS := {
	"ignis": [41, "Flashpoint", "The furnace takes a breath between pours. Fly then."],
	"cryo": [42, "Whiteout", "That horizon's a wall. Stay with the wing light."],
	"vespera": [43, "Crosswire", "Their clock starts when the shooting stops. Convenient."],
	"xylo": [44, "Moth", "When I blink, you turn. That was a blink."],
	"thalassa": [45, "Undertow", "Down in the trough. Let the wave take the spotlight."],
	"kharon": [46, "Mirage", "The moving lights are mine. Follow the ones that stay still."]
}
const SAFE_PACE := .8
const SPAN := GroundRoute.REJOIN - GroundRoute.FORK
const FIRST_GATE := GroundRoute.FORK + SPAN * .42
const SECOND_GATE := GroundRoute.FORK + SPAN * .74
const STAMPS := ["out", "fork", "rejoin", "combat_end", "arrival"]

var english := false
var slips: Array[Dictionary] = []
var live := {}

static func reference_seconds(shortcut: bool) -> float:
	return SPAN / (FlightState.SPEED * (1. if shortcut else SAFE_PACE))

func slip(sector: String) -> Dictionary:
	for record in slips:
		if record.sector == sector:
			return record
	return {}

func launch(sector: String, elapsed: float) -> void:
	live = {"sector":sector, "out":roundi(elapsed * 1000.), "fork":-1, "rejoin":-1,
		"combat_end":-1, "arrival":-1, "shortcut":false, "passes":0, "slot":-1, "sale":0}

func fork(shortcut: bool, elapsed: float) -> void:
	live.shortcut = shortcut
	live.fork = roundi(elapsed * 1000.)

func pace() -> float:
	if live.fork < 0 or live.rejoin >= 0:
		return 1.
	var lane := 1. if live.shortcut else SAFE_PACE
	return lane * .70 if live.passes == 1 else lane

func gap_open(elapsed: float) -> bool:
	return fposmod(elapsed - live.fork * .001, 8.) < 4.

func aligned(offset: Vector2, elapsed: float) -> bool:
	match live.sector:
		"ignis": return gap_open(elapsed)
		"cryo": return offset.y >= 1.
		"xylo": return offset.x <= -2.
		"thalassa": return offset.y <= -1.
		"kharon": return absf(offset.x) <= 5.
	return true

func advance(distance: float, offset: Vector2, elapsed: float) -> void:
	if live.fork < 0 or live.rejoin >= 0:
		return
	if live.passes == 0 and distance >= FIRST_GATE:
		live.passes = 2 if aligned(offset, elapsed) else 1
	elif live.passes == 1 and distance >= SECOND_GATE:
		live.passes = 3
	if distance >= GroundRoute.REJOIN:
		live.rejoin = roundi(elapsed * 1000.)

func guide(distance: float, offset: Vector2, elapsed: float) -> String:
	if live.fork < 0:
		return "CHOOSE AT THE FORK\nLEFT / CENTRE: SAFE 50s    RIGHT: SHORTCUT 40s"
	if live.rejoin >= 0:
		return "ILEX-7   /   %.1fs FLOWN\nOTHER LANE: %.1fs AT CRUISE (REFERENCE)" % [
			(live.rejoin - live.fork) * .001, reference_seconds(not live.shortcut)]
	var mark := "SAFE" if not live.shortcut else "SHORTCUT"
	var elapsed_lane: float = elapsed - live.fork * .001
	var top := "%s    /    %.1fs" % [mark, elapsed_lane]
	if live.passes >= 2:
		return top + ("\nSECOND PASS LOGGED" if live.passes == 3 else "\nCHANNEL CLEAR")
	if live.passes == 1:
		top += "    /    SECOND PASS"
	var cue := ""
	match live.sector:
		"ignis":
			cue = "VENTS OPEN" if gap_open(elapsed) else "POUR ACTIVE"
			cue += "   /   CHANGE IN %.1fs" % (4. - fposmod(elapsed_lane, 4.))
		"cryo": cue = "WING LIGHT   /   CLIMB ABOVE THE WALL"
		"vespera": cue = "PUBLIC DIAL STOPPED   /   CLEAR THE WING"
		"xylo": cue = "EYES   /   WAIT FOR BLINK" if elapsed_lane < 2. else "<<   MARK CHANNEL LEFT"
		"thalassa": cue = "SHELTERED BAND   /   DESCEND INTO TROUGH"
		"kharon": cue = "FIXED ROOF LAMPS   /   HOLD CENTRE"
	if live.sector != "vespera":
		var gate := SECOND_GATE if live.passes == 1 else FIRST_GATE
		top += "    /    %d m" % maxi(0, ceili(gate - distance))
		if aligned(offset, elapsed) and live.sector != "ignis":
			cue = "ON LINE   /   " + cue
	return top + "\n" + cue

func cleared(elapsed: float) -> void:
	live.combat_end = roundi(elapsed * 1000.)

func dock(elapsed: float, slot: int) -> bool:
	if slot < 0 or live.combat_end < 0 or live.rejoin < 0 or live.fork < 0:
		live = {}
		return false
	live.arrival = roundi(elapsed * 1000.)
	live.slot = slot
	slips.append(live)
	live = {}
	return true

func removed(v, item: String, amount: int, sale: bool) -> void:
	for record in slips:
		if record.slot < 0 or LOADS[record.sector] != item:
			continue
		if amount <= record.slot:
			record.slot -= amount
			continue
		# A multi-tonne sale moves the bid. Record only this lot's marginal price.
		if sale and v.orbit == 0 and Atlas.RESCUES.get(v.system_id) == record.sector:
			record.sale = v.quote(v.system_id, item, -record.slot - 1) - v.quote(v.system_id, item, -record.slot)
		record.slot = -1

func lost() -> void:
	live = {}
	for record in slips:
		record.slot = -1

func to_dict() -> Dictionary:
	return {"english":english, "slips":slips.duplicate(true), "live":live.duplicate()}

func _read(raw: Variant, v, finished: bool, earliest: int) -> Dictionary:
	if not raw is Dictionary or raw.size() != 10 or raw.get("sector") not in LOADS \
			or not raw.get("shortcut") is bool or not v._whole(raw.get("passes"), 3) \
			or not v._whole(raw.get("slot"), 27, -1) or not v._whole(raw.get("sale"), 1000000):
		return {}
	var r: Dictionary = raw.duplicate()
	var missing := false
	for key in STAMPS:
		if not v._whole(r.get(key), roundi(v.board.elapsed * 1000.) + 1, -1):
			return {}
		r[key] = int(r[key])
		if r[key] < 0:
			missing = true
		elif missing or r[key] < earliest:
			return {}
		else:
			earliest = r[key] + 1
	for key in ["passes", "slot", "sale"]:
		r[key] = int(r[key])
	if r.out < 0 or finished != (r.arrival >= 0) or (r.fork < 0 and (r.shortcut or r.passes != 0)) \
			or (r.rejoin >= 0 and r.passes < 2) or (not finished and (r.slot >= 0 or r.sale != 0)):
		return {}
	if r.slot >= 0:
		var prices: Array = v.cargo_prices.get(LOADS[r.sector], [])
		if r.sale != 0 or r.slot >= prices.size() or prices[r.slot] <= 0:
			return {}
	return r

func restore(data: Variant, v, pilot, route) -> String:
	if not data is Dictionary or not data.get("english") is bool or not data.get("live") is Dictionary \
			or not data.get("slips") is Array or data.slips.size() > LOADS.size() \
			or pilot.stats.sorties < route.photos.size() + data.slips.size():
		return "Invalid Night Line ledger."
	english = data.english
	var earliest := 0
	for raw in data.slips:
		var r := _read(raw, v, true, earliest)
		if r.is_empty() or not slip(r.sector).is_empty() or (route.timing() and r.sector == route.pin):
			return "Invalid or repeated time slip."
		slips.append(r)
		earliest = r.arrival
	if route.flying and route.timing():
		live = _read(data.live, v, false, earliest)
		if live.is_empty() or live.sector != route.pin \
				or (pilot.phase in ["ground_boss", "orbit", "orbit_boss", "asteroids", "docking"] and live.rejoin < 0) \
				or (pilot.phase in ["asteroids", "docking"]) != (live.combat_end >= 0):
			return "Invalid active timing run."
	elif not data.live.is_empty():
		return "Unexpected live punch."
	return ""
