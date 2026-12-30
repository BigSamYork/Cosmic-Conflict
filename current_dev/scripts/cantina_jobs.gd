extends RefCounted
## Offers are repeatable by port and contract number. Reconstructing the
## original terms on load avoids trusting a saved price or destination.
const Atlas := preload("res://scripts/star_atlas.gd")
const Sites := preload("res://scripts/planet_sites.gd")
const KINDS := ["delivery", "smuggling", "mining", "surface"]
# Original recording credits. The house resolves the present-day contact names.
const VOICE_CREDITS := ["Mara Quill", "Nine Knives", "Old Fen", "Dr. Sable"]
const ROLES := ["Quartermaster", "Fence", "Prospector", "Field surgeon"]
const TITLES := ["Cold chain", "Black manifest", "Iridium rush", "Dead channel"]
const GOODS := ["Vaccine coolers", "Forged transponders", "Iridium ore", "Field report"]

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
		if kind == "surface":
			pay *= 5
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
	# Retain the exact terms of pre-raise contracts, not arbitrary saved pay.
	if data.kind == "surface" and data.get("pay") == expected.pay / 5:
		expected.pay /= 5
	# JSON parses counters as floats. Compare fields numerically but return
	# the generated integers so terms remain stable through repeated saves.
	if expected.size() != data.size():
		return {}
	for key in expected:
		if data.get(key) != expected[key]:
			return {}
	return expected
