extends RefCounted

## Release a full native game fixture after the final image and sound assertions.
static func close_game(game: Node3D) -> void:
	var tree := game.get_tree()
	# Menu clicks normally outlive scene changes, so their player is a sibling of the game.
	var ui := tree.root.get_node_or_null("InterfaceSound") as AudioStreamPlayer
	if ui != null:
		ui.queue_free()
	game.sound.stop_all()
	game.queue_free()
	await tree.process_frame

	await wait_for_mix(tree)

static func wait_for_mix(tree: SceneTree) -> void:
	# AudioServer holds stopped playbacks until the next mix. A frame timer can
	# expire immediately after a slow capture. Bound the wait for a stalled driver.
	var freed_at := Time.get_ticks_usec()
	while true:
		await tree.process_frame
		var elapsed := (Time.get_ticks_usec() - freed_at) / 1000000.0
		if elapsed > AudioServer.get_time_since_last_mix() or elapsed > 0.25:
			break
	await tree.process_frame
