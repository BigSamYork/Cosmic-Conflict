extends RefCounted
## The Long Signal. Each stop is regenerated from the signing port and
## chapter, so a save never supplies a destination, objective or reward.
const Atlas := preload("res://scripts/star_atlas.gd")
const Sites := preload("res://scripts/planet_sites.gd")
const STORY := [
	["First light", "A buoy stopped answering. Carry its replacement clock to the next port.", 75, 480, ["courier"]],
	["The reply", "Someone is tapping on the dead frequency. Take a recorder out and bring back the tape.", 125, 560, ["courier", "home"]],
	["Broken teeth", "The tape contains a repair order. Find two tonnes of scrap for the receiver shop.", 340, 600, ["scrap"]],
	["Cold solder", "The coil needs iridium. Bring back two tonnes from a mining belt.", 420, 720, ["ore", "home"]],
	["Ghost station", "A ground relay is broadcasting under a retired callsign. Check its log and report back.", 560, 850, ["field", "home"]],
	["Borrowed voice", "A signal thief sold a copy of the log. Serve the warrant and bring back the key.", 680, 610, ["fugitive", "home"]],
	["Blackout ward", "A clinic lost power during the jamming. Deliver two tonnes of medkits through the interceptors.", 800, 480, ["meds"]],
	["Second opinion", "Two transmitters claim the same coordinates. Compare both surface records.", 960, 1050, ["field", "field"]],
	["The listening post", "Flush the raiders out of the relay corridor, then survey the listening post.", 1150, 875, ["patrol", "field"]],
	["Tender mercy", "Escort the repair tender. Take its calibration code back through the blockade.", 1375, 700, ["defense", "home"]],
	["Cut the feed", "Track the forger, silence the raiders guarding the uplink and get the key home.", 1650, 840, ["fugitive", "patrol", "home"]],
	["All stations", "Recover the last ground code, clear the approach and keep the relay tender alive for the first live broadcast.", 2100, 1250, ["field", "patrol", "defense"]],
]
const COMBAT := ["fugitive", "patrol", "defense"]

static func posting(origin: int, chapter: int, leg: int) -> Dictionary:
	if chapter < 0 or chapter >= STORY.size():
		return {}
	var spec: Array = STORY[chapter]
	var steps: Array = spec[4]
	if leg < 0 or leg >= steps.size():
		return {}
	var here := origin
	var route: Array[Dictionary] = []
	for i in steps.size():
		var task: String = steps[i]
		var stop := {"task": task, "target": origin, "planet": 0, "site": -1}
		if task != "home":
			stop = _find_stop(origin, here, chapter, i, task)
			if stop.is_empty():
				return {}
		here = stop.target
		route.append(stop)
	var current: Dictionary = route[leg]
	return {"kind":"relay", "source":origin, "target":current.target, "planet":current.planet, "site":current.site,
		"pay":spec[2], "limit":spec[3], "fleet":-1, "tons":0, "cabins":0, "hunted":chapter in [6, 9, 11],
		"contact":"Echo %02d" % (chapter + 1), "chapter":chapter, "leg":leg, "route":route, "task":current.task}

# Expand one jump at a time when no neighbouring system has a belt or
# landing site. Every stop must have a route on the starting drive.
static func _find_stop(origin: int, here: int, chapter: int, leg: int, task: String) -> Dictionary:
	var queue: Array[int] = [here]
	var seen := {here: true}
	var cursor := 0
	while cursor < queue.size():
		var via := queue[cursor]
		cursor += 1
		var choices := Atlas.nearby(via, Atlas.RANGES[0])
		if choices.is_empty():
			continue
		var offset := Atlas.roll(origin, 1300 + chapter * 4 + leg, choices.size())
		if chapter == 0 and origin == Atlas.HOME:
			offset = choices.find(origin - 1)
		for j in choices.size():
			var id := choices[(offset + j) % choices.size()]
			if seen.has(id) or id == origin or Atlas.siege(id) or Atlas.restricted(id) or Atlas.tier_between(here, id) > 0:
				continue
			if chapter < 4 and Atlas.law(id) == "Pirates":
				continue
			seen[id] = true
			var stop := {"task": task, "target": id, "planet": 0, "site": -1}
			if task == "field":
				for p in Atlas.planet_count(id):
					if Atlas.planet(id, p).landable:
						stop.planet = p
						stop.site = Atlas.roll(id, 1450 + chapter, 3)
						return stop
			elif task != "ore" or Atlas.has_belt(id):
				return stop
			queue.append(id)
	return {}

static func title(job: Dictionary) -> String:
	return "%02d  /  %s" % [job.chapter + 1, STORY[job.chapter][0]]

static func describe(job: Dictionary) -> String:
	var lines := PackedStringArray([STORY[job.chapter][1]])
	for i in job.route.size():
		var step: Dictionary = job.route[i]
		var place := Atlas.name_for(step.target)
		var action := ""
		match step.task:
			"courier": action = "Dock at " + place
			"home": action = "Report back to " + place
			"scrap": action = "Hand over 2 t of scrap at " + place
			"meds": action = "Hand over 2 t of medkits at " + place
			"ore": action = "Supply 2 t of iridium ore at " + place
			"field":
				var world := Atlas.planet(step.target, step.planet)
				action = "%s · %s on %s · %s" % [place, Sites.site_name(world, step.site), world.name, Sites.task_name(step.site)]
			"fugitive": action = "Hunt the fugitive at " + place
			"defense": action = "Protect the tender at " + place
			"patrol": action = "Clear two hostile wings at " + place
		lines.append("%s   %s" % ["Done" if i < job.leg else "Next" if i == job.leg else "Then", action])
	return "\n\n".join(lines)
