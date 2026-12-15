extends SceneTree

# Run Godot --headless --path current_dev --script <absolute path to this file>.
# Keep the installer, Windows export and application emblem on the same source.
const SIZES := [16, 24, 32, 48, 64, 128, 256]

func _initialize() -> void:
	var source := Image.new()
	var svg := FileAccess.get_file_as_string("res://icon.svg")
	if source.load_svg_from_string(svg, 4.0) != OK or source.is_empty():
		push_error("Cannot rasterize the application emblem")
		quit(1)
		return
	source.fix_alpha_edges()
	var images: Array[PackedByteArray] = []
	for side: int in SIZES:
		var image := source.duplicate() as Image
		image.resize(side, side, Image.INTERPOLATE_LANCZOS)
		images.append(image.save_png_to_buffer())

	var icon := FileAccess.open("res://cosmic-conflict.ico", FileAccess.WRITE)
	if icon == null:
		push_error("Cannot open the Windows icon for writing")
		quit(1)
		return
	icon.store_16(0)
	icon.store_16(1)
	icon.store_16(images.size())
	# One 16-byte directory entry per embedded 32-bit PNG. A side byte of
	# zero represents 256 pixels in the Windows icon directory.
	var offset := 6 + 16 * images.size()
	for i in images.size():
		var side: int = SIZES[i]
		icon.store_8(side % 256)
		icon.store_8(side % 256)
		icon.store_16(0)
		icon.store_16(1)
		icon.store_16(32)
		icon.store_32(images[i].size())
		icon.store_32(offset)
		offset += images[i].size()
	for png in images:
		icon.store_buffer(png)
	icon.close()
	print("ICON_SIZES=", SIZES)
	quit()
