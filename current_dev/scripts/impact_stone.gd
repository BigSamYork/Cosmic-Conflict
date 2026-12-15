extends RefCounted

# A chipped fragment has two offset fracture planes. The irregular waist
# lets it sit partly buried in an apron or tumble freely in a debris batch.
const Art := preload("res://scripts/industrial_art.gd")

static func chip(art: Art, center: Vector3, extent: Vector3, attitude: Basis, tint: Color, seed: float) -> void:
	var lower := PackedVector3Array()
	var upper := PackedVector3Array()
	var cut := center + attitude * (extent * Vector3(0.16, 0.82, -0.11))
	var foot := center - attitude * (extent * Vector3(0.07, 0.93, -0.14))
	for i in 6:
		var angle := i * TAU / 6.0 + 0.119 * sin(seed + i * 1.53)
		var side := Vector3(cos(angle), 0, sin(angle))
		var rim := side * (0.89 + 0.155 * sin(seed * 2.58 + i * 2.61))
		var bottom := rim - Vector3.UP * (0.36 + 0.22 * sin(seed * 1.17 + i * 0.79))
		var top := rim * (0.69 + 0.21 * cos(seed * 3.15 + i)) + Vector3(-0.09, 0.411 + 0.23 * side.z, 0.07)
		lower.append(center + attitude * (extent * bottom))
		upper.append(center + attitude * (extent * top))
	for i in 6:
		var j := (i + 1) % 6
		var a := lower[i]
		var b := lower[j]
		var c := upper[j]
		var d := upper[i]
		art.triangle(a, b, c, tint, (c - a).cross(b - a).normalized())
		art.triangle(a, c, d, tint, (d - a).cross(c - a).normalized())
		art.triangle(d, c, cut, tint, (cut - d).cross(c - d).normalized())
		art.triangle(b, a, foot, tint, (foot - b).cross(a - b).normalized())
