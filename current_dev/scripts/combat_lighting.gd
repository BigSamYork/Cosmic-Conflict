class_name CombatLighting
extends Node3D

const LIMIT := 5
const HIGH_LIMIT := 16
var lamps: Array[OmniLight3D] = []
var remaining := PackedFloat32Array()
var lifetimes := PackedFloat32Array()
var strengths := PackedFloat32Array()
var reduced := false
var quality: int = 1

func set_quality(level: int) -> void:
	quality = clampi(level, 0, 2)
	reduced = quality == 0
	if reduced:
		clear()

func flash(at: Vector3, tint: Color, radius: float, duration: float, strength: float) -> void:
	if reduced:
		return
	var cap: int = HIGH_LIMIT if quality >= 2 else LIMIT
	var r_boost: float = 1.32 if quality >= 2 else 1.0
	var s_boost: float = 1.28 if quality >= 2 else 1.0
	var slot := -1
	for i in range(mini(lamps.size(), cap)):
		if remaining[i] <= 0.0:
			slot = i
			break
	if slot < 0 and lamps.size() < cap:
		slot = lamps.size()
		var lamp := OmniLight3D.new()
		lamp.shadow_enabled = false
		lamp.omni_attenuation = 1.0
		add_child(lamp)
		lamps.append(lamp)
		remaining.append(0.0)
		lifetimes.append(0.0)
		strengths.append(0.0)
	elif slot < 0:
		slot = 0
		for i in range(1, mini(lamps.size(), cap)):
			if remaining[i] < remaining[slot]:
				slot = i
	var lamp := lamps[slot]
	lamp.global_position = at
	lamp.light_color = tint
	lamp.light_energy = strength * s_boost
	lamp.omni_range = radius * r_boost
	lamp.show()
	remaining[slot] = duration
	lifetimes[slot] = duration
	strengths[slot] = strength * s_boost

func advance(delta: float) -> void:
	for i in range(lamps.size()):
		if remaining[i] <= 0.0:
			continue
		remaining[i] = maxf(0.0, remaining[i] - delta)
		lamps[i].light_energy = strengths[i] * pow(remaining[i] / lifetimes[i], 2)
		if remaining[i] == 0.0:
			lamps[i].hide()

func clear() -> void:
	remaining.fill(0.0)
	for lamp in lamps:
		lamp.hide()
