class_name CombatLighting
extends Node3D

const LIMIT := 5
const HIGH_LIMIT := 16
var lamps: Array[OmniLight3D] = []
var remaining := PackedFloat32Array()
var lifetimes := PackedFloat32Array()
var strengths := PackedFloat32Array()
var colors := PackedColorArray()
var reduced := false
var quality: int = 1

func set_quality(level: int) -> void:
	quality = clampi(level, 0, 2)
	reduced = quality == 0
	if reduced:
		clear()
	elif quality == 1:
		# Lowering quality during several overlapping flashes must retire
		# surplus slots immediately, while retaining the allocated pool.
		for i in range(LIMIT, lamps.size()):
			remaining[i] = 0.0
			lamps[i].hide()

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
		colors.append(Color.WHITE)
	elif slot < 0:
		slot = 0
		for i in range(1, mini(lamps.size(), cap)):
			if remaining[i] < remaining[slot]:
				slot = i
	var lamp := lamps[slot]
	lamp.global_position = at
	colors[slot] = tint
	lamp.light_color = tint.lightened(0.23)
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
		var value := remaining[i] / maxf(lifetimes[i], 0.001)
		var tint := colors[i]
		# A short near-white ignition falls back to the material's hue.
		# Hot metal then dims to dull red, cooler electric flashes to blue.
		var ember := tint * (Color(0.87, 0.53, 0.36) if tint.r > tint.b else Color(0.48, 0.73, 0.92))
		var glow := ember.lerp(tint, smoothstep(0.0, 0.73, value))
		lamps[i].light_color = glow.lightened(0.23 * smoothstep(0.76, 1.0, value))
		lamps[i].light_energy = strengths[i] * value * value
		if remaining[i] == 0.0:
			lamps[i].hide()

func clear() -> void:
	remaining.fill(0.0)
	for lamp in lamps:
		lamp.hide()
