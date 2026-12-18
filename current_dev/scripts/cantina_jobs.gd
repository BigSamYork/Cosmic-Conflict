extends RefCounted
## Offers are repeatable by port and contract number. Reconstructing the
## original terms on load avoids trusting a saved price or destination.
const Atlas := preload("res://scripts/star_atlas.gd")
const Sites := preload("res://scripts/planet_sites.gd")
const KINDS := ["delivery", "smuggling", "mining", "surface"]
const NAMES := ["Mara Quill", "Nine Knives", "Old Fen", "Dr. Sable"]
const ROLES := ["Quartermaster", "Fence", "Prospector", "Field surgeon"]
const TITLES := ["Cold chain", "Black manifest", "Iridium rush", "Dead channel"]
const GOODS := ["Vaccine coolers", "Forged transponders", "Iridium ore", "Field report"]
const PROPS := [
	"Feel the frost on this flask? Same lining as my vaccine coolers. I need two tonnes of space all the way to the clinic.",
	"Every code in this case belonged to a ship that burned. Don't let customs hear any of them calling home.",
	"Watch the blue vein when I touch it. That's iridium. Bring me two fresh cores like this one.",
	"See that last pulse on the screen? It's a suit beacon. Land at the marked pad and check it on foot."
]
const GREETINGS := [
	"Sit. The freezer on my tender blew a seal. Get these doses to the clinic before someone notices the temperature log.",
	"No names on the boxes. No questions at customs. The last courier took a patrol round through the canopy.",
	"Don't bring me old stock. I need fresh cores from the belt to prove a claim. Save room in that hold.",
	"Our survey team went quiet. Fly to their pad and finish the work on foot. I'll pay when you're back in orbit."
]
const TIPS := [
	"Two tonnes. Leave both coolers sealed. They come off your manifest when you dock at the clinic.",
	"One tonne. Keep the transponders in the hold, even if a patrol starts asking questions. I pay on delivery.",
	"Take the belt run. Blast the rocks, then fly through the bright cores. A tractor makes it a whole lot easier.",
	"Check the pad code against your orders. Land, get out and do both halves of the job before you fly back."
]
const AGREED := [
	"I'll tell the clinic you're coming. Bring those doses home.",
	"We've never met. You know where to take the case.",
	"There's my claim. Let's see what you can get out of it.",
	"Your landing coordinates are in. Bring back the report."
]
const DECLINED := [
	"I'll find another pilot. Try not to waste their time too.",
	"Walk away. And forget you saw this case.",
	"Fine. There's always someone hungry enough to work a belt.",
	"I'd hoped for better. That team can't wait much longer."
]
const REMINDERS := [
	"The clinic has your transponder code. Leave the seals on until they take the coolers off your hands.",
	"You're still here? Customs will hear about that case before long.",
	"Two fresh cores from the claim. Let the dock scales tell me how good you are.",
	"Find the pad in your orders. If you hear a distress call, answer it in person."
]
const BUSY := [
	"I can read a manifest. Come back when you've finished your run.",
	"Too many names on your paperwork already. Lose a few.",
	"Finish the job you’ve got. Rocks aren't going anywhere.",
	"Someone else is counting on you. See to them first."
]

static func offer(origin: int, serial: int, kind: String) -> Dictionary:
	var role := KINDS.find(kind)
	if role == -1 or not Atlas.has_pub(origin):
		return {}
	var candidates := Atlas.nearby(origin, 10.0 if kind == "smuggling" else 5.4)
	if (kind == "mining" and Atlas.has_belt(origin)) or kind == "surface":
		candidates.push_front(origin)
	var seed_value := Atlas.roll(origin, 250 + role + 4 * serial, 100000)
	var first := seed_value % candidates.size()
	if serial == 0 and origin == Atlas.HOME:
		if kind == "delivery":
			first = candidates.find(origin - 1)
		elif kind in ["surface", "mining"]:
			first = 0
	for i in candidates.size():
		var id: int = candidates[(i + first) % candidates.size()]
		if Atlas.tier_between(origin, id) > 0 or Atlas.siege(id) or Atlas.restricted(id):
			continue
		var planet := 0
		if kind == "smuggling" and Atlas.distance(id, origin) < 5.5:
			continue
		if kind == "mining" and not Atlas.has_belt(id):
			continue
		if kind == "surface":
			planet = -1
			for p in Atlas.planet_count(id):
				var candidate := (p + seed_value) % Atlas.planet_count(id)
				if Atlas.planet(id, candidate).landable:
					planet = candidate
					break
			if planet == -1:
				continue
		var distance := Atlas.distance(id, origin)
		var risk := 2 if kind == "smuggling" else 1 if Atlas.law(id) == "Pirates" and origin != id else 0
		var quantity := 2 if kind in ["delivery", "mining"] else 1 if kind == "smuggling" else 0
		var pay := int([24, 52, 44, 65][role]) + ceili(distance * 6) + risk * 46
		return {"kind": kind, "source": origin, "serial": serial, "target": id, "planet": planet,
			"site": seed_value % 3 if kind == "surface" else -1, "quantity": quantity, "pay": pay,
			"risk": risk, "mined": 0}
	return {}

static func instructions(job: Dictionary) -> String:
	var to := Atlas.name_for(job.target)
	match job.kind:
		"smuggling":
			return "Deliver 1 t of forged transponders to %s. Expect armed interception at the destination and in police states." % to
		"mining":
			return "Mine %d fresh cores in the %s belt and bring them back to its docks. Collected %d / %d." % [job.quantity, to, job.mined, job.quantity]
		"surface":
			var planet := Atlas.planet(job.target, job.planet)
			return "%s at %s on %s. Return to orbit with the report." % [Sites.task_name(job.site), Sites.site_name(planet, job.site), planet.name]
	return "Carry %d t of vaccines to %s. Dock there to release the shipment." % [job.quantity, to]

static func restore(data: Variant) -> Dictionary:
	if not data is Dictionary or not data.get("kind") in KINDS:
		return {}
	for field in ["source", "serial", "mined"]:
		if not (data.get(field) is float or data.get(field) is int) or not is_finite(data[field]) or data[field] < 0 or data[field] != floorf(data[field]) or data[field] > 1000000000:
			return {}
	if data.source >= Atlas.COUNT:
		return {}
	var expected := offer(int(data.source), int(data.serial), data.kind)
	if expected.is_empty() or data.mined > (expected.quantity if data.kind == "mining" else 0):
		return {}
	expected.mined = int(data.mined)
	# JSON parses counters as floats. Compare fields numerically but return
	# the generated integers so terms remain stable through repeated saves.
	if expected.size() != data.size():
		return {}
	for key in expected:
		if data.get(key) != expected[key]:
			return {}
	return expected
