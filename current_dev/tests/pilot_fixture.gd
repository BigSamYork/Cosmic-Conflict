extends RefCounted
## Pre-apprenticeship checkpoint for tests that start in the established
## trading economy. The station career and full tour use the live new game.
static func docked() -> CampaignState:
	var p := CampaignState.new()
	p.voyage.enabled = true
	p.voyage.visits[str(CampaignState.Atlas.HOME)] = 1
	p.phase = "market"
	p.settled_sortie_id = p.sortie_id
	p.credits = 112
	p.shields = 0
	return p

static func load_into(game: Node) -> void:
	game.store = CampaignStore.new(game.normal_save_path)
	game.campaign = docked()
	var error: Error = game.store.save_game(game.campaign)
	assert(error == OK)
	game._resume_checkpoint()
