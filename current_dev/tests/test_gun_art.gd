extends SceneTree

const PORT := 1
const STARBOARD := 2

var failures: int = 0

func _initialize() -> void:
	for hull: String in CampaignState.SHIPS:
		var skin := FleetArt.mesh_for(hull).generate_triangle_mesh()
		var ports := FleetArt.engine_ports(hull)
		var radii := FleetArt.engine_radii(hull)
		var seated := ports.size() == (4 if hull == "titan" else 2) and radii.size() == ports.size()
		for i in mini(ports.size(), radii.size()):
			seated = seated and ports[i].z > 0.0 and radii[i] > 0.0 and is_finite(radii[i])
		check(seated, hull + " has a measured exhaust rim at every drive")
		for tier in FlightState.PRIMARY_NAMES.size():
			var ship := FrontierArt.player_ship(hull, tier)
			var rack := ship.get_node("PrimaryGuns") as Node3D
			check(rack.get_child_count() == GunAppearance.muzzle_points(tier).size(), "%s tier %d has one exterior mount per cockpit gun" % [hull, tier])
			for mount: Node3D in rack.get_children():
				var contact := contact_sides(skin, mount, rack.transform)
				var side := PORT if mount.name.begins_with("Port") else STARBOARD
				check(contact == side, "%s tier %d supports %s on the hull" % [hull, tier, mount.name])
			for side in ["Port", "Starboard"]:
				var pulse: MeshInstance3D = rack.get_node(side + "Pulse").get_child(0)
				check(pulse.mesh == FleetArt.mesh_for("twin_pulse", "guns"), "Stock pulse pair retained")
				if tier > 0:
					var outer: MeshInstance3D = rack.get_node(side + "Outer").get_child(0)
					check(outer.mesh == FleetArt.mesh_for("quad_plasma" if tier == 1 else "tachyon_beam", "guns"), "Optional pair matches equipped primary")
			ship.free()
	for hull: StringName in FleetArt.ARMOR_SEATS:
		var host := FleetArt.model(hull)
		var armor := FleetArt.heavy_armor(host)
		var skin := FleetArt.mesh_for(hull).generate_triangle_mesh()
		check(contact_sides(skin, armor) == (PORT | STARBOARD), "Both shoulder plates meet the " + str(hull) + " hull")
		armor.free()
		host.free()
	var panels: Array[Vector2i] = [Vector2i(690, 140), Vector2i(325, 660), Vector2i(1050, 660), Vector2i(685, 690), Vector2i(515, 650), Vector2i(860, 650)]
	check_rotor_registration()
	for hull in CampaignState.SHIPS:
		var frame: Image = read_png("res://assets/cockpits/%s.png" % hull)
		for level in [1, 2]:
			var filename := "upgrade_1_plasma_shroud.png" if level == 1 else "upgrade_2_outboard_autocannons.png"
			var guns: Image = read_png("res://assets/guns/" + filename)
			var result: Image = GunAppearance.composite(frame, guns)
			var aligned := true
			for point in GunAppearance.muzzle_points(level):
				aligned = aligned and result.get_pixelv(Vector2i(point)).a > 0.95
			check(aligned, "All four calibrated sources sit on the fitted housings: " + hull + "/" + filename)
			if level == 1:
				for x in [324, 1052]:
					check(clear_window(result, x), "Rotor visible behind inspection lip on %s at %d" % [hull, x])
			var preserved: bool = true
			for point in panels:
				preserved = preserved and result.get_pixelv(point).is_equal_approx(frame.get_pixelv(point))
			check(preserved, "Gun artwork preserves all cockpit displays: " + hull + "/" + filename)
			check(result.get_pixel(688, 350).a == 0.0, "Gun artwork keeps the windshield transparent")
			var visible_guns: int = 0
			for y in range(400, 610, 8):
				for x in range(100, 1270, 8):
					if frame.get_pixel(x, y).a == 0.0 and guns.get_pixel(x, y).a > 0.5 and result.get_pixel(x, y).a > 0.5:
						visible_guns += 1
			check(visible_guns > 20, "Upgraded emitter shrouds appear through the cockpit openings")
	print("GUN_ART_FAILURES=", failures)
	quit(failures)

# Check actual surface contact. Bounding boxes can overlap across the
# Bastion fork or above a curved shoulder even when the fitting floats.
func contact_sides(skin: TriangleMesh, mount: Node3D, frame := Transform3D.IDENTITY) -> int:
	var surface := mount.get_child(0) as MeshInstance3D
	var points := frame * mount.transform * surface.transform * surface.mesh.get_faces()
	var sides := 0
	for i in range(0, points.size(), 3):
		for j in 3:
			var a := points[i + j]
			var b := points[i + (j + 1) % 3]
			var hit := skin.intersect_segment(a, b)
			if not hit.is_empty():
				sides |= PORT if hit.position.x < 0.0 else STARBOARD
	return sides

func clear_window(frame: Image, x: int) -> bool:
	for offset in [Vector2i.ZERO, Vector2i(24, 0), Vector2i(-24, 0), Vector2i(0, 12), Vector2i(0, -12)]:
		if frame.get_pixelv(Vector2i(x, 528) + offset).a > 0.05:
			return false
	return true

func check_rotor_registration() -> void:
	var atlas := read_png("res://assets/guns/plasma_rotor.png")
	var cell := Vector2i(112, 84)
	check(atlas.get_size() == cell * Vector2i(8, 4), "All 32 rotor cells fit their calibrated windows")
	var phases := {}
	var registered := true
	for y in 4:
		for x in 8:
			var image := atlas.get_region(Rect2i(Vector2i(x, y) * cell, cell))
			phases[hash(image.get_data())] = true
			var bounds := image.get_used_rect()
			registered = registered and bounds.get_center().distance_to(cell / 2) <= 1.5
			registered = registered and bounds.size.x >= 72 and bounds.size.y >= 38
			registered = registered and image.get_pixelv(cell / 2).a > 0.95
	check(registered and phases.size() == 32, "All 32 distinct rotor poses remain centred on the bearing")

func read_png(path: String) -> Image:
	var image := Image.new()
	var error: Error = image.load_png_from_buffer(FileAccess.get_file_as_bytes(path))
	assert(error == OK, "Cannot decode gun test asset: " + path)
	return image

func check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		failures += 1
