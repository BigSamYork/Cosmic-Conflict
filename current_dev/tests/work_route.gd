extends RefCounted
## Staff the station through the same controllers, progress checks and
## clocks the shifts use. No credit grant or simulated promotions.
const Wash := preload("res://scripts/dish_wash.gd")
const Tables := preload("res://scripts/cantina_shift_rules.gd")
const Deck := preload("res://scripts/deckhand_rules.gd")
const STEP := 1.0 / 60.0

static func plate(job: Wash) -> bool:
	var index := job.completed
	if job.stage != Wash.PICK:
		return false
	job.take_or_stack()
	job.advance(1.2)
	for attempt in 3:
		for marker in job.plates[index].centers:
			if job.stage != Wash.SCRUB:
				break
			job.point(marker + Vector2.LEFT * 0.019, true, false)
			job.advance(0.37)
			for n in 70:
				if job.stage != Wash.SCRUB:
					break
				job.point(marker + Vector2.LEFT.rotated(TAU * n / 23.) * 0.019, true, true)
				job.advance(STEP)
			job.release()
			job.advance(0.07)
	job.advance(1.4)
	job.take_or_stack()
	job.advance(1.15)
	return job.completed == index + 1

# Take the side aisles. Check each crossing for other diners before
# committing to the walk. The kitchen and dining room have different gaps.
static func _walk(job: Tables, stop: Vector2) -> bool:
	if absf(stop.x - job.position.x) < 0.05:
		while not job.done() and not _clear(job, stop):
			job.advance(0.1, Vector2.ZERO)
	for frame in 200:
		var distance := job.position.distance_to(stop)
		if distance < 0.01:
			return true
		if job.done() or job.strikes:
			return false
		job.look(Vector2(Vector2.UP.angle_to(stop - job.position) - job.yaw, 0))
		job.advance(minf(0.08, distance / (Tables.CARRY if job.loadout else Tables.RUN)), Vector2.UP)
	return false

static func _clear(job: Tables, stop: Vector2) -> bool:
	for i in Tables.LANES.size():
		var guest := job.guests[i]
		if (guest.y - job.position.y) * (guest.y - stop.y) >= 0:
			continue
		var delay := absf(guest.y - job.position.y) / (Tables.CARRY if job.loadout else Tables.RUN)
		if absf(guest.x - sin(job.headings[i]) * 1.48 * delay - stop.x) < 1.30:
			return false
	return true

static func tray(job: Tables) -> bool:
	var goal := job.target()
	var side := signf(goal.x) * 3.03
	var here := signf(job.position.x) * 3.03 if absf(job.position.x) > 1.0 else 0.0
	var points: Array[Vector2] = []
	if goal.y < -5.0:
		if job.position.y > -5.0:
			if here == 0.0:
				here = side
				points.append(Vector2(here, 3.14))
			if job.position.y > 0:
				points.append(Vector2(here, -1.65))
			points.append(Vector2(here, -5.09))
		points.append(Vector2(goal.x, -5.09))
	else:
		if job.position.y < -5.0:
			points.append(Vector2(side, -5.09))
			points.append(Vector2(side, -1.65))
		elif here != side:
			points.append(Vector2(here, 3.14))
			points.append(Vector2(side, 3.14))
		points.append(Vector2(side, goal.y))
	for point in points:
		if not _walk(job, point):
			return false
	job.look(Vector2(Vector2.UP.angle_to(goal - job.position) - job.yaw, 0))
	return job.interact()

static func lift(job: Deck) -> bool:
	var before := job.completed
	for i in 2500:
		if job.done() or job.completed != before:
			break
		if job.ready():
			job.interact()
		job.advance(STEP, (job.target() - job.position).limit_length())
	return job.completed == before + 1

static func finish_unit(kind: String, job) -> bool:
	var done: int = job.completed
	match kind:
		"dishes": return plate(job)
		"tables":
			for i in 5:
				if not tray(job):
					break
				if job.completed != done:
					return true
		"hallway":
			preload("res://tests/test_hallway_shift.gd").complete_bay(job)
		"hangar": return lift(job)
	return job.completed == done + 1

static func clock_out(game: Node) -> void:
	var shift: Control = game.modal.get_child(0)
	if game._shift_kind == "dishes":
		shift._finish()
	else:
		shift._clock_out()

static func complete_shift(game: Node, kind: String, quota := 3) -> bool:
	game._port_order("shift", kind, 0)
	if game.mode != game.Mode.SHIFT:
		return false
	var shift = game.modal.get_child(0)
	shift.set_process(false)
	for i in quota:
		if not finish_unit(kind, shift.job):
			return false
		shift._checkpoint()
	clock_out(game)
	return game.mode == game.Mode.MARKET
