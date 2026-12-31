extends RefCounted
## The exchange owns the money. Sol records an order, never a second reward.
const Atlas := preload("res://scripts/star_atlas.gd")
const ALCOR := Atlas.HOME + Atlas.PLANE
const LOADS := {
	"ignis": ["relics", "grain"], "cryo": ["machinery"], "vespera": ["grain"],
	"xylo": ["grain"], "thalassa": ["chips"], "kharon": ["silk"]
}
const BRIEFS := {
	"ignis": "Kiln Ro wants Alcor's old glass weights. Relics must stay legal at every stop. Grain from another system also counts.",
	"cryo": "Pax Berg needs machinery. Compare the fuel bill before choosing a supplier.",
	"vespera": "Volt Hsu needs Grain. Compare the first and third bids before you commit to a load.",
	"xylo": "Moss Ivo's example from 33 Ceti: one tonne lost 8 CR; three made 11 CR. Today's prices may differ.",
	"thalassa": "Tarn Pike needs processors. The repair estimate after the storm is not a charge.",
	"kharon": "Orr Flint needs Spore silk. The person who flies the cargo signs the receipt."
}
const CALLS := {
	"ignis": [47, "Kiln Ro", "Older than our sun, and it still knows what a tonne is."],
	"cryo": [48, "Pax Berg", "Cheap gearbox. Expensive sky between here and there."],
	"vespera": [49, "Volt Hsu", "They loved your first tonne. They're less fond of your third."],
	"xylo": [50, "Moss Ivo", "Three on one tank, Kit. That's where the profit lives."],
	"thalassa": [51, "Tarn Pike", "Before you spend that profit, come look at this seam."],
	"kharon": [52, "Orr Flint", "Who flew it? Put that name on the paper."]
}
const TERMS := [67, "Sol", "You choose the cargo. You pay for the fuel. Whatever's left belongs to you."]
var receipts: Array[Dictionary] = []
var lot := {}

func receipt(sector: String) -> Dictionary:
	for signed in receipts:
		if signed.sector == sector:
			return signed
	return {}

func dispatch(v, route) -> Array:
	match route.pin:
		"ignis":
			if route.good != "relics":
				return TERMS
		"vespera":
			var id: int = route.target()
			if v.quote(id, "grain", -3) - v.quote(id, "grain", -2) >= v.quote(id, "grain", -1):
				return TERMS
		"xylo":
			if lot.is_empty() or lot.prices.size() != 3 or lot.pump != 0 or lot.estimate <= paid(lot) + lot.replacement + lot.repairs:
				return TERMS
		"thalassa":
			if lot.is_empty() or route.stage != route.Stage.LANDED or lot.estimate <= paid(lot) + lot.pump + lot.repairs:
				return TERMS
	return CALLS.get(route.pin, TERMS)

static func accepts(sector: String, good: String, source: int) -> bool:
	return sector in LOADS and good in LOADS[sector] and Atlas.RESCUES.get(source) != sector \
		and (good != "relics" or source == ALCOR)

func buy(v, route) -> void:
	var prices: Array = v.cargo_prices[route.good].slice(route.slot)
	lot = {"sector":route.pin, "good":route.good, "source":route.source, "prices":prices,
		"sold":0, "proceeds":0, "fuel":0, "replacement":0, "pump":0, "repairs":0,
		"estimate":v.quote(route.target(), route.good, -prices.size())}

func allows(v, id: int) -> bool:
	return lot.is_empty() or not v.banned(id, lot.good)

func record_jump(v, units: int) -> void:
	if lot.is_empty():
		return
	lot.fuel += units
	lot.replacement += units * v.fuel_price(v.system_id)

func remaining() -> int:
	return lot.prices.size() - lot.sold

func sell(v, first: int, amount: int) -> void:
	# Both ends of the slice may be inside a larger FIFO sale.
	var count := mini(remaining(), amount - first)
	lot.proceeds += v.quote(v.system_id, lot.good, -first - count) - v.quote(v.system_id, lot.good, -first)
	lot.sold += count

static func paid(record: Dictionary) -> int:
	var cost := 0
	for price: int in record.prices:
		cost += price
	return cost

static func net(record: Dictionary) -> int:
	return record.proceeds - paid(record) - record.pump - record.repairs

func sign_sale() -> String:
	var result := net(lot)
	receipts.append(lot)
	lot = {}
	return "Kit Mercer signed %d/6. Cash result: %+d CR. No bonus or reimbursement." % [receipts.size(), result]

func to_dict() -> Dictionary:
	return {"receipts":receipts.duplicate(true), "lot":lot.duplicate(true)}

func _read(raw: Variant, v, pilot) -> Dictionary:
	if not raw is Dictionary or raw.size() != 11 or not raw.get("sector") is String or not raw.get("good") is String \
			or not v._whole(raw.get("source"), Atlas.COUNT - 1) or not raw.get("prices") is Array \
			or raw.prices.is_empty() or raw.prices.size() > v.capacity("bastion"):
		return {}
	var record: Dictionary = raw.duplicate(true)
	record.source = int(raw.source)
	if not accepts(record.sector, record.good, record.source) or record.source not in v.visited \
			or v.banned(record.source, record.good) or v.banned(Atlas.RESCUES.find_key(record.sector), record.good):
		return {}
	for i in record.prices.size():
		if not v._whole(record.prices[i], 1000000, 1):
			return {}
		record.prices[i] = int(record.prices[i])
	for key in ["sold", "proceeds", "fuel", "replacement", "pump", "repairs", "estimate"]:
		if not v._whole(record.get(key), 1000000000):
			return {}
		record[key] = int(record[key])
	if record.sold > record.prices.size() or record.proceeds < record.sold or record.proceeds > record.sold * 1000000 \
			or record.estimate <= 0 or record.proceeds > pilot.earned or paid(record) + record.pump + record.repairs > pilot.spent \
			or record.replacement < 2 * record.fuel or record.replacement > 4 * record.fuel:
		return {}
	return record

func restore(data: Variant, v, pilot, route) -> String:
	if not data is Dictionary or not data.get("receipts") is Array or not data.get("lot") is Dictionary \
			or data.receipts.size() > LOADS.size() or pilot.stats.sorties < 12 + data.receipts.size() + int(route.stage == route.Stage.LANDED):
		return "Invalid freight ledger."
	for raw in data.receipts:
		var entry := _read(raw, v, pilot)
		if entry.is_empty() or entry.sold != entry.prices.size() or not receipt(entry.sector).is_empty() or (route.jo == null and route.pin == entry.sector):
			return "Invalid or duplicate freight receipt."
		receipts.append(entry)
	if route.stage == route.Stage.BUY:
		return "" if data.lot.is_empty() else "Unexpected freight lot."
	lot = _read(data.lot, v, pilot)
	if lot.is_empty() or lot.sector != route.pin or lot.source != route.source or lot.good != route.good or not allows(v, v.system_id) \
			or remaining() <= 0 or route.slot < 0 or (lot.sold > 0 and (route.slot != 0 or route.stage != route.Stage.LANDED)):
		return "Invalid freight in transit."
	var prices: Array = v.cargo_prices.get(route.good, [])
	if prices.slice(route.slot, route.slot + remaining()) != lot.prices.slice(lot.sold):
		return "The paid order does not match the remaining freight."
	return ""
