extends RefCounted
## Rill's ledger exists only after Kit accepts the retainer. A pin is not a contract.
const Atlas := preload("res://scripts/star_atlas.gd")
const Watch := preload("res://scripts/sunday_watch.gd")
const CAPH := Atlas.HOME - 1
const LOADS := {
	"ignis": ["grain"], "cryo": ["machinery"], "vespera": ["grain"],
	"xylo": ["grain"], "thalassa": ["chips"], "kharon": ["firearms", "silk"]
}
const BRIEFS := {
	"ignis": "Supply the borrowed oven so both shifts can eat in one pour break.",
	"cryo": "Bring gears for the cold store. The cutter crew can leave a meal for the next watch.",
	"vespera": "Provision the night kitchens so the relief crew can take over after dark.",
	"xylo": "Restock the mill boat. The kitchen launch can carry the next order.",
	"thalassa": "Bring control boards for the tide gate so Ola can leave the wheel.",
	"kharon": "The orchard watch needs Firearms or shelter cloth. Firearms are banned here: customs can seize them and selling them creates a warrant. Spore silk is legal."
}
enum Stage { BUY, LOADED, LANDED }

var lesson_done := false
var photos: Array[String] = []
var watch_good := ""
var nell: Watch
var pin := ""
var stage := Stage.BUY
var flying := false
var good := ""
var source := -1
var slot := -1

func target() -> int:
	if not lesson_done:
		return Atlas.HOME if stage == Stage.BUY else CAPH
	return Atlas.RESCUES.find_key(pin) if not pin.is_empty() else -1

func clear_lot() -> void:
	stage = Stage.BUY
	good = ""
	source = -1
	slot = -1

func reserved() -> bool:
	return nell == null and not pin.is_empty()

func begin_watch(v) -> String:
	if nell != null or photos.size() != LOADS.size() or not pin.is_empty() or flying:
		return "Finish Rill's six kitchen deliveries before starting Nell's watch."
	nell = Watch.new()
	v.message = "Nell: Six kitchen boats. Every one comes back empty. Pick a run to time."
	return ""

func launch(elapsed: float) -> void:
	flying = true
	if nell != null:
		nell.launch(pin, elapsed)

func land(v) -> String:
	flying = false
	if nell != null:
		if not nell.dock(v.board.elapsed, slot):
			return "No time slip. Reload the assigned tonne and fly again."
		var run: Dictionary = nell.slips.back()
		clear_lot()
		pin = ""
		return "Ilex-7 punched %.1f s. Payroll counted %.1f s. Sell the cargo separately. Jobs > Sunday Pay: %d/6." % [
			(run.arrival - run.out) * .001, (run.arrival - run.combat_end) * .001, nell.slips.size()]
	if stage == Stage.LOADED:
		stage = Stage.LANDED
		return "Relief flight complete. " + instruction(v)
	return "Cargo lost. Reload and fly the route again. " + instruction(v)

func choose(v, sector: String, ship: String) -> String:
	if not lesson_done or flying:
		return "Finish the current flight or trade lesson first."
	if nell != null:
		if not sector.is_empty() and (sector not in Watch.LOADS or not nell.slip(sector).is_empty() or sector == pin):
			return "Choose an untimed route."
		clear_lot()
		pin = sector
		v.message = instruction(v)
		return ""
	if not sector.is_empty():
		if sector not in LOADS or sector in photos or sector == pin:
			return "Choose an unsigned kitchen."
		if v.hold_used() >= v.capacity(ship):
			return "Unload one tonne first. Rill needs an empty bay."
	clear_lot()
	pin = sector
	v.message = "Released the reserved tonne. Cargo retained." if pin.is_empty() else "Rill reserved one empty tonne. Buy the requested lot outside the destination system."
	return ""

func eligible(item: String, system: int) -> bool:
	if nell != null:
		return not pin.is_empty() and Watch.LOADS[pin] == item and system != target()
	if not lesson_done:
		return item == "grain" and system == Atlas.HOME
	return not pin.is_empty() and item in LOADS[pin] and system != target()

func bought(v, item: String, first: int) -> void:
	if stage == Stage.BUY and eligible(item, v.system_id) and (lesson_done or v.orbit == 0):
		good = item
		source = v.system_id
		# The exchange consumes oldest first. Track the actual purchased tonne,
		# not just a matching commodity or price already in the hold.
		slot = first
		stage = Stage.LOADED

func removed(item: String, amount: int) -> void:
	if item != good:
		return
	slot -= amount
	if slot < 0:
		clear_lot()

func qualifies(v, item: String, amount: int) -> bool:
	return nell == null and stage == (Stage.LANDED if lesson_done else Stage.LOADED) and item == good \
		and amount > slot and v.system_id == target() and v.orbit == 0

func sign_sale(v, item: String) -> String:
	if not lesson_done:
		lesson_done = true
		for id: int in Atlas.RESCUES:
			v.reveal(id)
		return "Rill: Six kitchens need relief. Choose one under Jobs > Sunday Pay."
	photos.append(pin)
	if pin == "kharon":
		watch_good = item
	pin = ""
	if photos.size() == LOADS.size():
		return "Six photographs. Rill funds a year of kitchen flights. Meet Nell under Jobs > Sunday Pay."
	return "Kitchen signed. %d/6 photographs. Choose another under Jobs > Sunday Pay." % photos.size()

func instruction(v) -> String:
	if nell != null:
		if pin.is_empty():
			return "Six time slips. Review Ilex's punches and Gant's payroll copy." if nell.slips.size() == 6 else "Choose a timing run. Both approaches count. No empty bay required."
		var load_name: String = v.GOODS[Watch.LOADS[pin]][0]
		if stage == Stage.BUY:
			return "Buy 1 t of %s outside %s. Recovered cargo does not qualify." % [load_name, Atlas.name_for(target())]
		if flying:
			return "Bring the %s in safely. Left or centre: safe. Right: shortcut. I'm timing both." % load_name
		return "Carry %s to %s's first port. Launch a timing run before selling." % [load_name, Atlas.name_for(target())]
	if not lesson_done and stage == Stage.BUY:
		return "Buy 1 t of Grain at Astra Station (Trade > General), then sell it at Caph's first port."
	if lesson_done and pin.is_empty():
		return "Six kitchens signed. Meet Nell under Jobs > Sunday Pay." if photos.size() == LOADS.size() else "Choose a kitchen. Each route reserves one tonne of empty space."
	var destination := Atlas.name_for(target())
	if stage == Stage.BUY:
		return "Buy 1 t outside %s, then travel there. Keep one tonne empty." % destination
	var cargo: String = v.GOODS[good][0]
	if flying:
		return "Fly the relief run and dock with the %s aboard." % cargo
	if stage == Stage.LANDED or not lesson_done:
		return "Sell %d t of %s at %s's first port to include Rill's tonne. Oldest lots sell first." % [slot + 1, cargo, destination]
	return "Carry %s to %s's first port. Launch the relief flight before selling." % [cargo, destination]

func to_dict() -> Dictionary:
	var data := {"version": 1, "lesson": lesson_done, "photos": photos.duplicate(), "watch": watch_good,
		"pin": pin, "stage": stage, "flying": flying, "good": good, "source": source, "slot": slot}
	if nell != null:
		data.version = 2
		data.nell = nell.to_dict()
	return data

func restore(data: Variant, v, pilot) -> String:
	if not data is Dictionary or data.get("version") not in [1, 2, 1., 2.] or not v.work.registered \
			or data.has("nell") != (data.version == 2) \
			or not data.get("lesson") is bool or not data.get("photos") is Array or not data.get("flying") is bool \
			or not data.get("pin") is String or not data.get("good") is String or not data.get("watch") is String \
			or not v._whole(data.get("stage"), Stage.LANDED) or not v._whole(data.get("source"), Atlas.COUNT - 1, -1) \
			or not v._whole(data.get("slot"), v.capacity(pilot.ship) - 1, -1):
		return "Invalid Sunday Pay record."
	lesson_done = data.lesson
	pin = data.pin
	stage = int(data.stage)
	flying = data.flying
	good = data.good
	source = int(data.source)
	slot = int(data.slot)
	watch_good = data.watch
	if lesson_done:
		if not (int(v.visits.get(str(CAPH), 0)) & 1):
			return "Missing Caph lesson."
		for id: int in Atlas.RESCUES:
			if not v.known(id):
				return "Missing kitchen coordinates."
	elif not pin.is_empty() or not data.photos.is_empty() or stage > Stage.LOADED:
		return "Sunday flight before the trade lesson."
	for sector in data.photos:
		if not sector is String or sector not in LOADS or sector in photos \
				or not (int(v.visits.get(str(Atlas.RESCUES.find_key(sector)), 0)) & 1):
			return "Invalid kitchen photograph."
		photos.append(sector)
	if photos.size() > pilot.stats.sorties or (watch_good not in LOADS.kharon if "kharon" in photos else not watch_good.is_empty()):
		return "Invalid orchard watch record."
	if data.has("nell"):
		if photos.size() != LOADS.size() or stage == Stage.LANDED or (not pin.is_empty() and (pin not in Watch.LOADS or pilot.ship.is_empty())):
			return "Invalid handoff from Rill to Nell."
		nell = Watch.new()
		var error := nell.restore(data.nell, v, pilot, self)
		if not error.is_empty():
			return error
	elif not pin.is_empty() and (pin not in LOADS or pin in photos or v.hold_used() >= v.capacity(pilot.ship)):
		return "Invalid Sunday reservation."
	if flying and (pin.is_empty() or not v.run.is_empty() or pilot.phase == "market" or pilot.sector != pin \
			or v.system_id != target() or v.orbit != 0 or pilot.sortie_id == pilot.settled_sortie_id or stage == Stage.LANDED):
		return "Invalid kitchen flight."
	if not flying and not pin.is_empty() and pilot.phase != "market" and v.run.is_empty() and pilot.sector == pin:
		return "Missing kitchen flight record."
	if stage == Stage.BUY:
		return "" if slot == -1 and source == -1 and good.is_empty() else "Unexpected Sunday cargo."
	if not eligible(good, source) or source not in v.visited or slot < 0 or slot >= v.cargo_prices.get(good, []).size() \
			or v.cargo_prices[good][slot] <= 0 or v.banned(source, good):
		return "Missing purchased Sunday cargo."
	if stage == Stage.LANDED and (not (int(v.visits.get(str(target()), 0)) & 1) or pilot.stats.sorties <= photos.size()):
		return "Missing Sunday landing."
	return ""
