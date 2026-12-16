class_name RadarDish
extends RangeTarget

const JAM_DURATION: float = 12.0
const JAM_RANGE: float = 700.0
const ROTATION_SPEED: float = 0.75
var biological := false
var dish: Node3D
var sector := "ignis"

func _ready() -> void:
	collision_layer = 2
	collision_mask = 0
	armor = 5
	transform = FlightState.rail_frame(travel)
	position = VectorArt.ground_point(lane.x, travel) + Vector3.UP * 1.5
	if sector in ["vespera", "xylo", "thalassa", "kharon"]:
		position.y = 0.5
	var plate := Vector2(1.81, 1.81) if biological else Vector2(2.36, 2.29)
	var grade := GroundArt.footing_heights(transform, sector, plate)
	var foot := clampf(grade.y + 0.22, -1.69, 2.65)
	if sector == "thalassa":
		foot = 0.0
	add_child(EncounterArt.radar_mast(11.0, biological, foot))
	if sector == "kharon" and not biological:
		var housing := FleetArt.model("kharon_marine_radar_base", "ground")
		housing.position.y = 11.0
		add_child(housing)
		dish = FleetArt.model("kharon_marine_radar_bar", "ground")
	else:
		dish = EncounterArt.radar_dish(biological)
	dish.position.y = 11
	add_child(dish)
	FleetArt.add_pilot_hull(self)
	var base := GroundArt.foundation(self, sector, plate, grade, foot)
	if base != null:
		FleetArt.add_pilot_hull(base)
	var collider := CollisionShape3D.new()
	var shape := SphereShape3D.new()
	shape.radius = 5.0
	collider.position.y = 11
	collider.shape = shape
	add_child(collider)
	animate(0.0)

func animate(time: float) -> void:
	if destroyed or dish == null:
		return
	dish.rotation.y = fposmod(time * ROTATION_SPEED + phase, TAU)

func aim_point() -> Vector3:
	return dish.global_position
