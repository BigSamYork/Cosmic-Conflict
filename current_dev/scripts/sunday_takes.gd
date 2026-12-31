extends RefCounted
## External preview recordings only. Never resolve a path supplied by the manifest.
const SPEAKERS := {
	3: "Rill", 10: "Penny", 12: "Penny", 14: "Penny",
	15: "Nell", 16: "Ilex-7", 20: "Sol", 24: "Jo",
	9: "Mara Quill", 11: "Penny", 13: "Penny", 25: "Penny", 26: "Gant", 27: "Penny",
	28: "Jo", 29: "Jo", 32: "Penny", 72: "Penny",
	41: "Flashpoint", 42: "Whiteout", 43: "Crosswire", 44: "Moth", 45: "Undertow", 46: "Mirage",
	47: "Kiln Ro", 48: "Pax Berg", 49: "Volt Hsu", 50: "Moss Ivo", 51: "Tarn Pike", 52: "Orr Flint",
	53: "Dr. Ember", 54: "Dr. Neve", 55: "Dr. Lumen", 56: "Dr. Sorrel", 57: "Dr. Brine", 58: "Dr. Sirocco",
	60: "Rill", 63: "Rill", 64: "Nell", 65: "Ilex-7", 67: "Sol", 71: "Jo", 73: "Ilex-7", 76: "Nell",
	77: "Nine Knives", 78: "Dr. Sable", 79: "Mara Quill", 80: "Nine Knives",
	85: "Rill", 86: "Rill", 87: "Rill", 88: "Rill"
}

const LOCAL := {
	42: ["Rime cant", "Sha veer, nok tal. Suun kai, vela nor.", "bb5a86be97d91391fb7a857c705a1051efbb565d268dcb74936dd1dae9540f2d"],
	44: ["Reed cant", "Ii, shika. Ko vel. Ii! Shika.", "8e9f6c9b345fb997b0f96f83a5c47b0982b088153290c1bbff8d3b71cbd95b3f"],
	45: ["Sounding cant", "Doh rum vey. Konna sa, loh maru.", "308b832df3004d20c2feba02d535f67452956b39b90022ec748c06bb036d8fe5"],
	46: ["Dune cant", "Reh tal, sahri en. Saal nuri, saal.", "b85faa2042e22bbe4f1589bbf56bb9d905b7ce527f8342b34b15aa9ce312365a"]
}

static func recording(number: int, actor: String, caption: String, english := false) -> AudioStreamWAV:
	if "--sunday-pay" not in OS.get_cmdline_user_args() or SPEAKERS.get(number) != actor:
		return null
	var cinema := OS.get_environment("SUNDAY_PAY_CINEMA").strip_edges().replace("\\", "/").trim_suffix("/")
	if not cinema.is_absolute_path() or cinema.contains("://"):
		return null
	var folder := cinema.simplify_path().get_base_dir().path_join("Voice")
	var manifest := folder.path_join("Takes.json")
	var book := JSON.new()
	if not FileAccess.file_exists(manifest) or book.parse(FileAccess.get_file_as_string(manifest)) != OK or not book.data is Array:
		return null
	var expected := "Takes/%03d_%s.wav" % [number, actor.replace(".", "").replace(" ", "_").replace("-", "_")]
	var language: String = LOCAL[number][0] if number in LOCAL else "English"
	var spoken: String = LOCAL[number][1] if number in LOCAL else caption
	var digest := ""
	for take in book.data:
		if not take is Dictionary or take.get("number") != number:
			continue
		if not digest.is_empty() or take.get("character") != actor or take.get("language") != language \
				or take.get("subtitle") != caption or take.get("spoken") != spoken \
				or not take.get("file") is String or take.file.replace("\\", "/") != expected \
				or not take.get("sha256") is String or take.sha256.length() != 64:
			return null
		digest = take.sha256
	if english and number in LOCAL and not digest.is_empty():
		expected = "English_Alternates/" + expected.get_file()
		digest = LOCAL[number][2]
	var path := folder.path_join(expected)
	if digest.is_empty() or not FileAccess.file_exists(path) or FileAccess.get_sha256(path) != digest:
		return null
	var stream := AudioStreamWAV.load_from_file(path)
	if stream == null or stream.format != AudioStreamWAV.FORMAT_16_BITS or stream.stereo or stream.mix_rate != 24000 or stream.get_length() <= 0:
		return null
	return stream
