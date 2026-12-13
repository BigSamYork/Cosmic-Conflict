extends RefCounted

const SOURCE := "res://assets/voice/bosses.json"
const AUDIO_DIR := "res://assets/voice/bosses/"
const EVENTS := ["arrival", "hurt_1", "hurt_2", "hurt_3"]
static var transcripts: Dictionary = {}
static var recordings: Dictionary = {}

static func cue(sector: String, orbital: bool, event: String) -> Dictionary:
	if transcripts.is_empty():
		transcripts = JSON.parse_string(FileAccess.get_file_as_string(SOURCE))
		var index: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(AUDIO_DIR + "generated-bosses.json"))
		for clip in index.clips:
			recordings[clip.id] = clip
	var role := "%s_%s" % [sector, "orbit" if orbital else "ground"]
	if not transcripts.has(role) or not event in EVENTS:
		return {}
	var id := role + "_" + event
	var names := SectorCatalog.ORBITAL_BOSSES if orbital else SectorCatalog.GROUND_BOSSES
	var clip: Dictionary = recordings[id]
	return {"id": id, "pages": clip.captions, "seconds": clip.seconds,
		"text": transcripts[role][event], "audio": AUDIO_DIR + id + ".wav", "speaker": names[sector]}
