extends SceneTree

var failures: int = 0

func _initialize() -> void:
	var expected := PackedVector2Array([Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.DOWN])
	var cells: Array[Rect2] = []
	for name: String in CockpitInstruments.PANELS:
		var rect: Rect2 = CockpitInstruments.PANELS[name].rect
		check(Rect2(Vector2.ZERO, CockpitInstruments.ATLAS_SIZE).encloses(rect), "Instrument fits the atlas: " + name)
		for old in cells:
			check(not rect.intersects(old), "Instrument atlas cells are disjoint: " + name)
		cells.append(rect)
		var corners := PackedVector2Array(CockpitInstruments.PANELS[name]["corners"])
		var inverse: Basis = CockpitInstruments.inverse_projection(corners)
		var matches: bool = true
		for i in range(4):
			var projected: Vector3 = inverse * Vector3(corners[i].x, corners[i].y, 1)
			var uv := Vector2(projected.x, projected.y) / projected.z
			matches = matches and uv.distance_to(expected[i]) < 0.0001
		check(matches, "Perspective UV mapping matches supplied corners: " + name)
	var frames := PackedStringArray(["res://assets/cockpit_overlay.png"])
	for ship: String in CampaignState.SHIPS:
		frames.append("res://assets/cockpits/%s.png" % ship)
	for filename in frames:
		var image := Image.new()
		var decoded: Error = image.load_png_from_buffer(FileAccess.get_file_as_bytes(filename))
		check(decoded == OK and image.get_size() == Vector2i(1376, 768), "Cockpit shares the calibrated image dimensions: " + filename.get_file())
		check(image.get_pixel(688, 350).a == 0.0 and image.get_pixel(690, 608).a > 0.9, "Transparent windows and opaque structure preserved: " + filename.get_file())
		if filename.get_file() != "cockpit_overlay.png":
			check_canopy_trim(image, filename.get_file())
	check_objective_rows()
	print("COCKPIT_LAYOUT_FAILURES=", failures)
	quit(failures)

func check_canopy_trim(frame: Image, ship: String) -> void:
	var mask := Image.new()
	var status := mask.load_png_from_buffer(FileAccess.get_file_as_bytes("res://assets/cockpits/trim/" + ship))
	check(status == OK and mask.get_height() <= frame.get_height(), "Trim projection for " + ship)
	if status != OK:
		return
	var missed := 0
	var coverage := Vector3i.ZERO
	for y in range(0, mask.get_height(), 2):
		for x in range(0, mask.get_width(), 2):
			var c := mask.get_pixel(x, y)
			if maxf(c.r, maxf(c.g, c.b)) < 0.3:
				continue
			coverage += Vector3i(int(c.r > 0.4), int(c.g > 0.4), int(c.b > 0.4))
			missed += int(frame.get_pixel(x, y).a < 0.90)
			if mask.get_width() < frame.get_width():
				missed += int(frame.get_pixel(frame.get_width() - 1 - x, y).a < 0.90)
	check(missed == 0, "Enamel, markings and spill stay on opaque fittings for " + ship)
	check(coverage.x > 500 and coverage.y > 20 and coverage.z > 500, "All three trim passes contribute for " + ship)

func check_objective_rows() -> void:
	var panels := CockpitInstruments.new()
	for text: String in ["DODGE EGG SHIPS / GOLD CARGO / GUARDIANS RETALIATE IF ATTACKED",
			"GUIDE THE CLINIC BOAT / SPARE RED BROOD / RAIDERS ARE HOSTILE",
			"GENERATORS THEN CORE / OR DETONATE ALL SIX MAGAZINES",
			"PULLING UP INTO THE BELT / COMPUTING A SAFE CORRIDOR"]:
		var lines := panels.objective_rows(text)
		check(lines.size() == 2 and " ".join(lines) == text, "Both combiner rows preserve the full objective")
		for row in lines:
			var span := panels.font.get_string_size(row, HORIZONTAL_ALIGNMENT_LEFT, -1, 19)
			check(span.x <= 472, "Objective fits the combiner without shrinking: " + row)
	panels.free()

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
