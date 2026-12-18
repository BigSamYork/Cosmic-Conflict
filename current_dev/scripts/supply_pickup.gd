class_name SupplyPickup
extends Node3D

signal sound_requested(id: String)

const Recovery := preload("res://scripts/recovery_art.gd")
const RADIUS: float = 3.2
const SALVAGE_CREDITS := 50
var kind: String = "shield"
var active: bool = true
var age: float = 0.0
var model: Node3D

func _ready() -> void:
	assert(kind in ["shield", "ordnance", "flare"])
	model = Recovery.supply(kind)
	add_child(model)

func color() -> Color:
	return VectorArt.CYAN if kind == "shield" else VectorArt.AMBER if kind == "ordnance" else Color("#f49dce")

func _available(campaign: CampaignState, flight: FlightState) -> float:
	match kind:
		"shield":
			return clampf(flight.max_shields - flight.shields, 0, 25)
		"ordnance":
			if campaign.secondary or campaign.swarm_launcher or campaign.emp_launcher:
				return clampi(int(CampaignState.SHIPS[campaign.ship]["ammo"]) - flight.ammo, 0, 2)
		"flare":
			if campaign.countermeasures:
				return clampi(CampaignState.FLARE_CAPACITY - campaign.flares, 0, 1)
	return 0

func _description(amount: float) -> String:
	if amount <= 0:
		return "%s SALVAGE / +%d CR" % [kind.to_upper(), SALVAGE_CREDITS]
	match kind:
		"shield":
			if amount < 1:
				return "SHIELD SUPPLY / TOP OFF SHIELDS"
			return "SHIELD SUPPLY / +%d SHIELDS" % roundi(amount)
		"ordnance":
			return "ORDNANCE SUPPLY / +%d SHARED UNITS" % int(amount)
		"flare":
			return "FLARE SUPPLY / +1 DEDICATED CHARGE"
	return ""

func label(campaign: CampaignState, flight: FlightState) -> String:
	var amount := _available(campaign, flight)
	if amount <= 0 and campaign.voyage.enabled:
		if campaign.voyage.hold_used() >= campaign.voyage.capacity(campaign.ship):
			return "SPARE PARTS / HOLD FULL"
		return "SPARE PARTS / FLY THROUGH FOR SCRAP"
	return _description(amount) + " / FLY THROUGH"

func advance(delta: float, previous: Vector3, pilot: Vector3, enabled: bool, campaign: CampaignState, flight: FlightState) -> String:
	if not active:
		return ""
	visible = enabled
	age += delta
	model.rotation.y = age * 0.8
	if not enabled or flight.hull <= 0:
		return ""
	var closest: Vector3 = Geometry3D.get_closest_point_to_segment(global_position, previous, pilot)
	if closest.distance_to(global_position) > RADIUS + flight.collision_radius:
		return ""
	active = false
	hide()
	var amount := _available(campaign, flight)
	if amount <= 0:
		if campaign.voyage.enabled:
			if campaign.voyage.add_cargo(campaign.ship, "scrap", 1) == 0:
				return "HOLD FULL / SPARE PARTS LEFT BEHIND"
			sound_requested.emit("salvage_mineral")
			return "SPARE PARTS / +1 SCRAP"
		campaign.reward(SALVAGE_CREDITS)
		sound_requested.emit("salvage_mineral")
		return _description(amount)
	match kind:
		"shield":
			flight.shields += amount
		"ordnance":
			flight.ammo += int(amount)
		"flare":
			campaign.flares += int(amount)
	sound_requested.emit("supply_" + kind)
	return _description(amount)
