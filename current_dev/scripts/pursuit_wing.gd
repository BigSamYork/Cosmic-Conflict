class_name PursuitWing
extends RefCounted
## Shared orders for a warrant patrol, hostile navy or siege. The saved threat
## and warrant level reproduce the same wing on resuming a dogfight.

enum Force { POLICE, TACTICAL, NAVY, SIEGE }

var force: Force
var title := "WARRANT PATROL"
var waves := 2
var reinforcement_delay := 4.5
var armor_scale := 1.7
var intercept_at := 2.4
var laser_interval := 2.2
var laser_damage := 15.0
var missile_reload := 0.72
var missile_damage := 22.0
var opening_delay := 0.0

func is_fleet() -> bool:
	return force == Force.NAVY or force == Force.SIEGE

func _init(level: Force) -> void:
	force = level
	match level:
		Force.TACTICAL:
			title = "TACTICAL POLICE"
			waves = 3
			reinforcement_delay = 4.3
			armor_scale = 1.85
			intercept_at = 2.2
			laser_interval = 2.1
			laser_damage = 16
			missile_reload = 0.66
			missile_damage = 25
		Force.NAVY:
			title = "NAVAL BLOCKADE"
			waves = 4
			reinforcement_delay = 3.3
			armor_scale = 2.35
			intercept_at = 1.6
			laser_interval = 1.65
			laser_damage = 21
			missile_reload = 0.56
			missile_damage = 30
		Force.SIEGE:
			title = "SIEGE"
			waves = 4
			reinforcement_delay = 4.5
			armor_scale = 1.85
			intercept_at = 2.0
			laser_interval = 1.8
			laser_damage = 18
			missile_reload = 0.6
			missile_damage = 28
			# The heavy guns take a moment to acquire their first lock.
			opening_delay = 1.6
