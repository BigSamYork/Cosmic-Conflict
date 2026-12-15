class_name EncounterArt
extends RefCounted

const FieldBurst := preload("res://scripts/field_burst.gd")
const HULL := Color("#829aa4")
const TRIM := Color("#536b77")
const GOLD := Color("#d49c60")
const PARKING_BAYS := [Vector3(22, -6, -45), Vector3(38, -6, -55), Vector3(22, 5, -72), Vector3(38, 5, -72)]

static func warm_cache() -> void:
	for factory in [light_fighter, strike_fighter, delta_fighter, escort_gunship, web_drone, radar_dish, pirate_skirmisher, heat_plume, thermal_emitter, siege_runner, battleship, missile_turret, station]:
		var model: Node3D = factory.call()
		model.free()

static func heat_plume() -> Node3D:
	return FieldBurst.new(FieldBurst.Medium.FIRE)

static func thermal_emitter() -> Node3D:
	return FleetArt.model("boss_thermal_lens")

static func web_drone() -> Node3D:
	return FleetArt.model("web_drone")

static func pirate_skirmisher() -> Node3D:
	return FleetArt.model("pirate")

static func radar_dish(biological: bool = false) -> Node3D:
	return FleetArt.model("sensory_fan" if biological else "survey_dish", "ground")

static func radar_mast(height: float, biological: bool, foot := 0.0) -> Node3D:
	var mast := FleetArt.model("sensory_stalk" if biological else "radar_pedestal", "ground")
	mast.position.y = foot
	# Keep the cap under the rotating collar, even on the longer boss masts.
	mast.scale.y = (height - 1.95 - foot) / 8.68 if biological else (height - 2.35 - foot) / 8.0
	return mast

static func missile_turret() -> Node3D:
	return FleetArt.model("boss_launcher")

static func light_fighter() -> Node3D:
	return FleetArt.model("engine_scout")

static func strike_fighter() -> Node3D:
	return FleetArt.model("strike")

static func delta_fighter() -> Node3D:
	return FleetArt.model("delta")

static func siege_runner() -> Node3D:
	return FleetArt.model("siege")

static func escort_gunship() -> Node3D:
	return FleetArt.model("escort")

static func battleship() -> Node3D:
	return FleetArt.model("cruiser")

static func station() -> Node3D:
	return FleetArt.model("astra_terminal", "ground")
