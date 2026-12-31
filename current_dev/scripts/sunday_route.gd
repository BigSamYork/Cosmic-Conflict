extends RefCounted
## Rill's ledger exists only after Kit accepts the retainer. A pin is not a contract.
const Atlas := preload("res://scripts/star_atlas.gd")
const Watch := preload("res://scripts/sunday_watch.gd")
const Freight := preload("res://scripts/sunday_freight.gd")
const Line := preload("res://scripts/sunday_line.gd")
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
var sol: Freight
var jo: Line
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
	if sol != null:
		sol.lot = {}
	stage = Stage.BUY
	good = ""
	source = -1
	slot = -1

func reserved() -> bool:
	return jo.kit_bay() if jo != null else nell == null and not pin.is_empty()

func locked() -> bool:
	return jo != null and jo.locked()

func begin_line(v) -> String:
	if jo != null or sol == null or sol.receipts.size() != 6 or not pin.is_empty() or flying:
		return "Bring Jo all six freight receipts first."
	jo = Line.new()
	v.message = "Jo: Rill paid for the boats. Nell found the hours. Sol found the wages. I need a wingmate."
	return ""

func begin_watch(v) -> String:
	if nell != null or photos.size() != LOADS.size() or not pin.is_empty() or flying:
		return "Finish Rill's six kitchen deliveries before starting Nell's watch."
	nell = Watch.new()
	v.message = "Nell: Six kitchen boats. Every one comes back empty. Pick a run to time."
	return ""

func begin_freight(v) -> String:
	if sol != null or nell == null or nell.slips.size() != Watch.LOADS.size() or not pin.is_empty() or flying:
		return "Bring Sol all six of Ilex's time slips first."
	sol = Freight.new()
	v.reveal(Freight.ALCOR)
	v.message = "Sol: You choose the cargo. You pay for the fuel. Whatever's left belongs to you."
	return ""

func timing() -> bool:
	return nell != null and sol == null

func launch(pilot) -> void:
	flying = true
	if jo != null:
		jo.launch(pilot, pin)
	elif timing():
		nell.launch(pin, pilot.voyage.board.elapsed)

func land(pilot) -> String:
	var v = pilot.voyage
	flying = false
	if jo != null:
		return jo.land(pilot, self)
	if timing():
		if not nell.dock(v.board.elapsed, slot):
			return "No time slip. Reload the assigned tonne and fly again."
		var run: Dictionary = nell.slips.back()
		clear_lot()
		pin = ""
		return "Ilex-7 punched %.1f s. Payroll counted %.1f s. Sell the cargo separately. Jobs > Sunday Pay: %d/6." % [
			(run.arrival - run.out) * .001, (run.arrival - run.combat_end) * .001, nell.slips.size()]
	if stage == Stage.LOADED:
		stage = Stage.LANDED
		return ("Freight landed. " if sol != null else "Relief flight complete. ") + instruction(v)
	return "Cargo lost. Reload and fly the route again. " + instruction(v)

func choose(v, sector: String, ship: String) -> String:
	if not lesson_done or flying:
		return "Finish the current flight or trade lesson first."
	if jo != null:
		var error := jo.select_run(self, sector)
		if error.is_empty():
			v.message = instruction(v)
		return error
	if nell != null:
		if not sector.is_empty():
			if sector not in LOADS or sector == pin:
				return "Choose a different route."
			if sol != null and not sol.receipt(sector).is_empty():
				return "Kit already signed this receipt."
			if timing() and not nell.slip(sector).is_empty():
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
	if jo != null:
		return false
	if sol != null:
		return Freight.accepts(pin, item, system)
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
		if sol != null:
			sol.buy(v, self)

func removed(v, item: String, amount: int, sale: bool) -> void:
	if item != good:
		return
	if sol != null and amount > slot and sale and stage == Stage.LANDED and v.system_id == target() and v.orbit == 0:
		sol.sell(v, slot, amount)
		slot = 0
		return
	slot -= amount
	if slot < 0:
		clear_lot()

func qualifies(v, item: String, amount: int) -> bool:
	if timing() or item != good or stage != (Stage.LANDED if lesson_done else Stage.LOADED) \
			or v.system_id != target() or v.orbit != 0:
		return false
	return amount >= slot + (sol.remaining() if sol != null else 1)

func sign_sale(v, item: String) -> String:
	if sol != null:
		var text := sol.sign_sale()
		clear_lot()
		pin = ""
		return text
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
	if jo != null:
		return jo.instruction(self)
	if sol != null:
		if pin.is_empty():
			return "Six receipts signed. Kit's own account is complete." if sol.receipts.size() == 6 else "Pick an account, buy a legal lot, fly the local course and sell at the first port."
		if stage == Stage.BUY:
			return "Buy the listed stock outside %s. The first matching purchase sets your lot size." % Atlas.name_for(target())
		var load := "%d t of %s" % [sol.remaining(), v.GOODS[good][0]]
		if flying:
			return "Keep %s aboard through docking. The price risk is yours." % load
		if stage == Stage.LANDED:
			var order := " Sell %d t including older stock." % (slot + sol.remaining()) if slot else ""
			return "Sell %s at %s's first port." % [load, Atlas.name_for(target())] + order
		return "Carry %s to %s's first port. Launch the freight flight before selling." % [load, Atlas.name_for(target())]
	if nell != null:
		if pin.is_empty():
			return "Six time slips. Meet Sol under Jobs > Sunday Pay." if nell.slips.size() == 6 else "Choose a timing run. Both approaches count. No empty bay required."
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
	if sol != null:
		data.version = 3
		data.sol = sol.to_dict()
	if jo != null:
		data.version = 4
		data.jo = jo.to_dict()
	return data

func restore(data: Variant, v, pilot) -> String:
	if not data is Dictionary or not v._whole(data.get("version"), 4, 1) or not v.work.registered \
			or data.has("nell") != (data.version >= 2) or data.has("sol") != (data.version >= 3) \
			or data.has("jo") != (data.version == 4) \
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
		if photos.size() != LOADS.size() or (stage == Stage.LANDED and not data.has("sol")) or (not pin.is_empty() and (pin not in Watch.LOADS or (pilot.ship.is_empty() and not data.has("jo")))):
			return "Invalid handoff from Rill to Nell."
		if data.has("jo"):
			jo = Line.new()
		if data.has("sol"):
			sol = Freight.new()
		nell = Watch.new()
		var error := nell.restore(data.nell, v, pilot, self)
		if not error.is_empty():
			return error
		if sol != null:
			if nell.slips.size() != Watch.LOADS.size():
				return "Missing Night Line time slips."
			error = sol.restore(data.sol, v, pilot, self)
			if not error.is_empty():
				return error
			if jo != null:
				if sol.receipts.size() != 6 or stage != Stage.BUY:
					return "Missing freight receipts for Jo."
				error = jo.restore(data.jo, v, pilot, self)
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
