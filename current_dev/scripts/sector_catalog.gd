class_name SectorCatalog
extends RefCounted

const LEGACY: Array[String] = ["ignis", "cryo", "vespera", "xylo"]
const AVAILABLE: Array[String] = ["ignis", "cryo", "vespera", "xylo", "thalassa", "kharon"]
const NAMES: Dictionary = {
	"ignis": "Ignis Prime",
	"cryo": "Cryo-Vex",
	"vespera": "Vespera-9",
	"xylo": "Xylo-Mire",
	"thalassa": "Thalassa Reach",
	"kharon": "Kharon Dunes"
}
const GROUND_BOSSES: Dictionary = {"ignis": "Vulcan Siege Runner", "cryo": "Glacier Bore-Mech", "vespera": "Overlord Defense Core", "xylo": "Bio-Titan Goliath", "thalassa": "Tempest Gunship", "kharon": "Sunforge Colossus"}
const ORBITAL_BOSSES: Dictionary = {"ignis": "Solar Flare Cruiser", "cryo": "Cryo-Carrier Hydra", "vespera": "Stealth Dreadnought Nyx", "xylo": "Hive Mother Leviathan", "thalassa": "Storm Ark", "kharon": "Obelisk Sovereign"}
const ACCENTS: Dictionary = {"ignis": Color("#ff984b"), "cryo": Color("#6eebed"), "vespera": Color("#e88ce9"), "xylo": Color("#98cf64"), "thalassa": Color("#72d8ff"), "kharon": Color("#e8bf65")}
const DESCRIPTIONS: Dictionary = {
	"ignis": "Volcanic canyon / flowing lava / volcanic bombs",
	"cryo": "Glacial ruptures / rare Glacier Mauler / ice belt",
	"vespera": "Neon city / falling maglevs / ringed orbital giant",
	"xylo": "Alien swamp / canopy predator / living hive fleet",
	"thalassa": "Storm ocean / offshore platforms / lightning / manta interceptors",
	"kharon": "Desert ruins / meteor impacts / siege walkers"
}

const DISTRESS := {
	"ignis": "THE LAST POUR / Every freighter has a shield. Find a way home for the workers who made them.",
	"cryo": "ONE MORE PASSENGER / Meet the repair tender. The greenhouse ward needs power all the way to orbit.",
	"vespera": "LAST TRAIN / Clear a quiet boarding lane for the three groups under the terminal flares.",
	"xylo": "BRING THE REEDS / The clinic keeper needs a skiff and a quiet passage through the hive.",
	"thalassa": "THE WRENCH / Reach the Aegis-4 and find out why its engineer won't cut a compartment loose.",
	"kharon": "THE LAST COORDINATE / Protect the pad courier or disable the walker at the wired relay."
}
const DISPATCH := {
	"ignis": "Night shift aboard. The forewoman found her own signature on the register. The ink was dry.",
	"cryo": "The ward gained a passenger on the way up. He's the only one without a second entry.",
	"vespera": "The families made it. An empty train just asked permission to unload them again.",
	"xylo": "Clinic aboard. I can hear the reeds breathing on both channels. One is unplugged.",
	"thalassa": "Your sister came aboard with her wrench. A minute later she called from the wreck to ask for it.",
	"kharon": "All three transports arrived. The director found a second manifest in the wire. Every name, even mine."
}

static func name_for(sector: String) -> String:
	assert(NAMES.has(sector), "Unknown sector: " + sector)
	return NAMES[sector]

static func dispatch_for(sector: String, boarding: String) -> String:
	if sector == "vespera" and not boarding.is_empty():
		return ("The covered ramp got all three groups aboard." if boarding == "covered" else "All three groups crossed the quiet lane.") + " An empty train just asked to unload them again."
	return DISPATCH.get(sector, "")

static func home_report(sector: String, arrivals: Dictionary, boarding: String = "", reeds: String = "") -> String:
	var method: String = arrivals.get(sector, "")
	var detail := {
		"mold":"The apprentice brought the mold across.", "converter":"The converter held through launch.",
		"cradle":"Every compartment made the short tow.", "relay":"The disabled walker still leans over the relay.",
		"courier":"The courier delivered the third pad.", "detour":"The clinic boat took the outside passage.",
		"brood_passage":"The guardians stayed with the brood."
	}
	var backups := {"ignis":"They used the service tunnel.", "cryo":"The battery cart made the transfer.",
		"kharon":"The crew copied the relay cartridge aboard.", "thalassa":"The long tow cable held."}
	var prefix: String = backups.get(sector, "") if method == "backup" else detail.get(method, "")
	if sector == "xylo" and not method.is_empty() and not reeds.is_empty():
		var cargo := "You brought the reeds." if reeds == "pallet" else "The skiff got the reeds by water."
		var route := "The clinic took the outside passage." if method == "detour" else "The brood stayed calm."
		return "%s %s I hear the reeds on both channels. One is unplugged." % [cargo, route]
	return (prefix + " " if not prefix.is_empty() else "") + dispatch_for(sector, method if sector == "vespera" and not method.is_empty() else boarding)
