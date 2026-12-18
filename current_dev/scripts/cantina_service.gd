extends IndustrialArt
## The same tableware is used at the kitchen pass, in first person and
## on the booths. Coordinates are in metres with the tray deck at Y = 0.

const Job := preload("res://scripts/cantina_shift_rules.gd")
const CHINA := Color("#ebdfc5")
const BAND := Color("#176974")
const BRASS := Color("#c68b4f")
const WOOD := 0.59

func ware(loadout: int, carried := false) -> void:
	var dirty := loadout == Job.EMPTIES
	if carried:
		_tray()
	if dirty or loadout & Job.SOUP:
		_bowl(Vector3(-0.064 if dirty or loadout & Job.ALE else 0, 0, -0.015), dirty)
	if dirty or loadout & Job.ALE:
		_mug(Vector3(0.124 if dirty or loadout & Job.SOUP else 0, 0, -0.011), dirty)

func _bowl(at: Vector3, dirty: bool) -> void:
	rod(at, at + Vector3.UP * 0.013, 0.074, CHINA, PAINT, 36, 0.096)
	hoop(at + Vector3.UP * 0.013, Vector3.UP, 0.092, 0.0028, BAND)
	var base := at + Vector3.UP * 0.012
	rod(base, base + Vector3.UP * 0.032, 0.059, CHINA, PAINT, 36, 0.086)
	rod(base + Vector3.UP * 0.032, base + Vector3.UP * 0.044, 0.086, BAND, PAINT, 36, 0.094)
	var top := base + Vector3.UP * 0.044
	hoop(top, Vector3.UP, 0.0925, 0.0058, CHINA, PAINT, 36)
	rod(top, top + Vector3.UP * 0.001, 0.089, CHINA if dirty else Color("#bc5215"), PAINT, 36)
	for i in (7 if dirty else 19):
		var angle := i * 2.42
		var piece := top + Vector3(cos(angle), 0, sin(angle)) * (0.015 + 0.055 * fposmod(i * 0.759, 1.0))
		var broth: Color = [Color("#af5a2c"), Color("#66783c"), Color("#d49b4f")][i % 3]
		oval(piece, Vector3(0.010, 0.002 if dirty else 0.006, 0.006), broth, PAINT, Basis(Vector3.UP, angle), 7, 4)
	rod(top + Vector3(0.037, 0, -0.015), top + Vector3(0.113, 0.06, -0.087), 0.004, ALLOY, STEEL, 9, 0.006)

func _mug(at: Vector3, dirty: bool) -> void:
	var top := at + Vector3.UP * 0.135
	rod(at, top, 0.044, Color("#a26737"), STEEL, 28, 0.053)
	for y in [0.012, 0.093, 0.129]:
		hoop(at + Vector3.UP * y, Vector3.UP, 0.045 + y * 0.064, 0.004, BRASS, STEEL)
	for i in 15:
		var dir := Vector3.RIGHT.rotated(Vector3.UP, i * TAU / 15)
		rod(at + dir * 0.045 + Vector3.UP * 0.018, at + dir * 0.050 + Vector3.UP * 0.084, 0.002, BRASS, STEEL, 6)
	hoop(at + Vector3(0.054, 0.074, 0), Vector3.BACK, 0.036, 0.0075, BRASS)
	rod(top, top + Vector3.UP * 0.001, 0.050, Color("#392013") if dirty else Color("#b86b1a"), PAINT, 28)
	if not dirty:
		for i in 22:
			var foam := top + Vector3.RIGHT.rotated(Vector3.UP, i * 2.31) * fposmod(i * 0.0121, 0.042)
			oval(foam, Vector3(0.014, 0.009, 0.015), CHINA, PAINT, Basis.IDENTITY, 8, 5)

func _tray() -> void:
	box(Vector3.DOWN * 0.011, Vector3(0.55, 0.022, 0.35), Color("#995132"), 0.009, Basis.IDENTITY, WOOD)
	for edge in [-1, 1]:
		box(Vector3(0, 0.005, edge * 0.17), Vector3(0.546, 0.025, 0.012), BRASS, 0.004, Basis.IDENTITY, STEEL)
		box(Vector3(edge * 0.27, 0.005, 0), Vector3(0.012, 0.025, 0.35), BRASS, 0.004, Basis.IDENTITY, STEEL)
		for j in [-1, 1]:
			var screw := Vector3(edge * 0.253, 0.0003, j * 0.146)
			rod(screw, screw + Vector3.UP * 0.0035, 0.005, BRASS)
