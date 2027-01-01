extends Node3D

enum Mode { TITLE, FLIGHT, PAUSE, COMPLETE, TRANSITION, MARKET, DEBUG, SAVE_ERROR, CAMPAIGN_COMPLETE, NAMED_GAMES, EXPEDITION, HOLD, JUMP, SHIFT, INSTALL }
const Installation := preload("res://scripts/ship_installation.gd")
var installation: Installation
var fitting_focus: Control
var fitting_cockpit := false
const Atlas := preload("res://scripts/star_atlas.gd")
const SundayCinema := preload("res://scripts/sunday_cinema.gd")
const SundayWatch := preload("res://scripts/sunday_watch.gd")
const SundayLine := preload("res://scripts/sunday_line.gd")
const SundayEscort := preload("res://scripts/sunday_escort.gd")
var line_escort: SundayEscort
const PlanetExpedition := preload("res://scripts/planet_expedition.gd")
const CargoManifest := preload("res://scripts/cargo_manifest.gd")
const JumpTransit := preload("res://scripts/jump_transit.gd")
const EncounterTransit := preload("res://scripts/encounter_transit.gd")
var passage: EncounterTransit
var passage_veil := ColorRect.new()
var expedition: PlanetExpedition
var surface_started := 0.0
var hold_origin: Mode
var modal: CanvasLayer
var checkpoint_elapsed := 0.0
var named_games_origin: Mode
var terrain_warmup := -1

var flight := FlightState.new()
const PilotBindings := preload("res://scripts/pilot_bindings.gd")
const AndroidFlightControls := preload("res://scripts/android_flight_controls.gd")
var touch_controls: AndroidFlightControls
var mode: Mode = Mode.TITLE:
	set(value):
		if value != Mode.TITLE and astra_overview != null:
			astra_overview.finish()
			astra_overview = null
		mode = value
		passage_veil.visible = mode in [Mode.TRANSITION, Mode.MARKET]
		if touch_controls != null:
			touch_controls.visible = mode == Mode.FLIGHT
			# Handle passage taps directly. A held Skip finger must not
			# turn into a mouse trigger when flight controls take over.
			Input.emulate_mouse_from_touch = mode != Mode.FLIGHT and not (mode == Mode.TRANSITION and passage != null)
			if mode == Mode.FLIGHT:
				cursor = get_viewport().get_visible_rect().size * 0.5
		_sync_flight_view()
const ChaseCamera := preload("res://scripts/chase_camera.gd")
var camera: Camera3D
var chase_camera: ChaseCamera
const SKY_LIGHT := [Vector3(0.56, 0.43, 0.51), Vector3(1.0, 0.78, 0.60), Vector3(0.97, 0.99, 1.0), Vector3(0.13, 0.18, 0.27)]
const STUDIO_KEY := Vector3(-0.46, 0.81, 0.36)
# Haze tint and extinction in inverse metres. The denser wet valleys lose
# distant silhouettes first while nearby threats remain readable.
const HAZE := {
	"ignis": [Color("#79514a"), 0.00184],
	"cryo": [Color("#8099ae"), 0.00156],
	"vespera": [Color("#4f506a"), 0.00204],
	"xylo": [Color("#537970"), 0.00282],
	"thalassa": [Color("#416276"), 0.00222],
	"kharon": [Color("#ac7d57"), 0.00136],
}
const GRAPHICS_NAMES: Array[String] = ["LOW", "MEDIUM", "HIGH"]
var headlamp := SpotLight3D.new()
var weapon_lamp := SpotLight3D.new()
var high_sun_light := DirectionalLight3D.new()
var high_rim_light := DirectionalLight3D.new()
var credit_hoops := preload("res://scripts/credit_hoops.gd").new()
const RescueConvoy := preload("res://scripts/rescue_convoy.gd")
var rescue_convoy: RescueConvoy
var orbit_story_beat := 0
var homecoming_clock := -1.0
var homecoming_knocks := 0
const Piledriver := preload("res://scripts/kharon_piledriver.gd")
var combat_lights := CombatLighting.new()
var surface_weather := SurfaceWeather.new()
var surface_events := preload("res://scripts/surface_events.gd").new()
var canopy_shade := 0.0
var interference := preload("res://scripts/signal_interference.gd").new()
var cabin_hazards := CabinHazards.new()
var surface_flight := false
const PlayerDestruction := preload("res://scripts/player_destruction.gd")
var ship_loss: PlayerDestruction
var cockpit_artwork: TextureRect
var cockpit_foredeck: TextureRect
var cockpit_livery := ShaderMaterial.new()
var hull_plate := Label.new()
var hull_plate_mount := Node2D.new()
var cockpit_skin: String = ""
const COCKPITS := {
	"rook": {
		"frame": preload("res://assets/cockpits/rook.png"), "deck": preload("res://assets/cockpits/foredecks/rook.png"),
		"enamel": Color("#d3dcd7"), "stripe": Color("#e84a29"), "trim": preload("res://assets/cockpits/trim/rook.png"),
	},
	"hawk": {
		"frame": preload("res://assets/cockpits/hawk.png"), "deck": preload("res://assets/cockpits/foredecks/hawk.png"),
		"enamel": Color("#89a8be"), "stripe": Color("#f6b544"), "trim": preload("res://assets/cockpits/trim/hawk.png"),
	},
	"titan": {
		"frame": preload("res://assets/cockpits/titan.png"), "deck": preload("res://assets/cockpits/foredecks/titan.png"),
		"enamel": Color("#566d83"), "stripe": Color("#e79143"), "trim": preload("res://assets/cockpits/trim/titan.png"),
	},
	"bastion": {
		"frame": preload("res://assets/cockpits/bastion.png"), "deck": preload("res://assets/cockpits/foredecks/bastion.png"),
		"enamel": Color("#8a82ae"), "stripe": Color("#dcc98f"), "trim": preload("res://assets/cockpits/trim/bastion.png"),
	},
	"emergency": {
		"frame": preload("res://assets/cockpits/emergency.png"), "deck": preload("res://assets/cockpits/foredecks/emergency.png"),
		"enamel": Color("#ef923e"), "stripe": Color("#f1e3c5"), "trim": preload("res://assets/cockpits/trim/emergency.png"),
	},
}
var gun_level_displayed: int = 0
var rotor_mount := Node2D.new()
var rotors: Array[Sprite2D] = []
var rotor_speed: float = 0.0
var rotor_phase: float = 0.0
var muzzle_points := PackedVector2Array([Vector2(488, 544), Vector2(888, 544)])
var player_probe_shape := SphereShape3D.new()
var player_probe := PhysicsShapeQueryParameters3D.new()
var canyon_normal := Vector3.UP
var waterline_rids: Array[RID] = []
var world: Node3D
var targets: Array[RangeTarget] = []
var turrets: Array[GroundTurret] = []
const ROAD_TURRET_START := 330.0
const ROAD_TURRET_SPACING := 220.0
var next_road_turret := 0
var towers: Array[DestructibleTower] = []
var explosions: Array[DestructionEffect] = []
var director := FlightDirector.new()
var mission_world: MissionWorld
var approaching_belt: MissionWorld
var approaching_boss: MissionWorld
var retired_world: Node3D
var belt_entry: Transform3D
var launch_approach: LaunchApproach
var launch_prepared: bool = false
var ground_chunks: Array[Node3D] = []
var ground_horizon: Node3D
var ground_branch: GroundBranch
var next_ground_chunk: float = -VectorArt.CHUNK_LENGTH
var sequence: String = ""
var sequence_time: float = 0.0
const TRANSIT_LEGS := {
	"station_departure": FlightDirector.UNDOCK_DURATION, "warp_alignment": FlightDirector.ALIGN_DURATION,
	"hyperspace": LaunchApproach.HYPERSPACE_DURATION, "planet_descent": FlightDirector.DESCENT_DURATION,
	"ground_victory": DestructionEffect.DURATION, "ascent": FlightDirector.ASCENT_DURATION,
	"blockade_exit": FlightDirector.BOSS_TURN_DURATION,
	"orbital_victory": FlightDirector.VICTORY_DURATION, "belt_transfer": FlightDirector.BELT_TRANSFER_DURATION,
	"belt_exit": FlightDirector.BELT_COAST_DURATION, "belt_climb": FlightDirector.BELT_CLIMB_DURATION,
	"station_approach": FlightDirector.STATION_APPROACH_DURATION, "docking": FlightDirector.DOCK_DURATION,
}
const NEXT_LEG := {
	"station_departure": "warp_alignment", "warp_alignment": "hyperspace", "hyperspace": "planet_descent",
	"ground_victory": "ascent", "orbital_victory": "belt_transfer",
	"belt_exit": "belt_climb", "belt_climb": "station_approach", "station_approach": "docking",
}
var transit_time_at_leg_start: float = 0.0
var sequence_log: Array[String] = []
var resume_mode: Mode = Mode.FLIGHT
var docked: bool = false
const DOCK_POSE := Transform3D(Basis.IDENTITY, Vector3(28, 15, -80))
var capture_marks: Dictionary = {}
var largest_phase_jump: float = 0.0
var largest_phase_turn: float = 0.0
var minimum_render_size := Vector2(100000, 100000)
var blocked_primary_hits: int = 0
var stunned_gunships: int = 0
var missiles: Array[EnemyMissile] = []
var debris: Array[BreakupEffect] = []
const ImpactSpray := preload("res://scripts/impact_spray.gd")
const Discharge := preload("res://scripts/discharge_art.gd")
var impact_sprays: Array[ImpactSpray] = []
var parasites: Array[CanopyParasite] = []
var torpedoes: Array[PlayerTorpedo] = []
var emp_pulses: Array[EMPPulse] = []
var flare_clouds: Array[FlareCloud] = []
const MAX_PLAYER_ORDNANCE: int = 18
var mineral_pickups: Array[MineralPickup] = []
var volatile_blasts: Array[VolatileBlast] = []
var heat_vents: Array[HeatVent] = []
var frost_fields: Array[FrostField] = []
var lightning_fields: Array[StormLightning] = []
var ocean_material: ShaderMaterial
var ocean_age: float = 0.0
var ground_age: float = 0.0
var falling_ice: Array[FallingIce] = []
var laser_gates: Array[CityLaserGate] = []
var city_traffic: CityTraffic
var xylo_fields: Array[XyloField] = []
var xylo_rovers: XyloRovers
var burrow_serpent: BurrowSerpent
var sky_icy_mix: float = 0.0
var sky_city_mix: float = 0.0
var sky_swamp_mix: float = 0.0
var sky_ocean_mix: float = 0.0
var sky_desert_mix: float = 0.0
var sky_planet_visibility: float = 1.0
var launch_sky_start: float = 0.0
var launch_city_start: float = 0.0
var launch_swamp_start: float = 0.0
var launch_ocean_start: float = 0.0
var launch_desert_start: float = 0.0
var thermal_sweeps: Array[ThermalSweep] = []
var rock_fragments: Array[Asteroid] = []
var rock_debris: Array[RockBreakup] = []
const MAX_ROCK_FRAGMENTS: int = 48
const MAX_MINERAL_PICKUPS: int = 32
var salvage_rng := RandomNumberGenerator.new()
var campaign: CampaignState
const AstraOverview := preload("res://scripts/astra_overview.gd")
var astra_overview: AstraOverview
var hangar_observation: bool = false
var hangar_cam_preset: int = 0
var hangar_look_offset := Vector2.ZERO
var hangar_zoom_fov: float = 75.0
var store := CampaignStore.new()
var normal_save_path: String = "user://campaign.json"
var sunday_pay := true
var is_campaign: bool = false
var choosing_new_operation: bool = false
var boss: BossEncounter
const VICTORY_ACK_DELAY := 2.55
var victory_reply := ""
var station: Node3D
var god_mode: bool = false
var zero_heat: bool = false
var infinite_ammo: bool = false
var one_hit_kill: bool = false
var auto_burst_cooling: bool = false
var debug_previous: Mode = Mode.PAUSE
var phase_log: Array[String] = []
const MAX_MISSILES: int = 12
var hud: FlightHUD
var sound: SynthAudio
var music: AmbientMusic
var computer_voice: ComputerVoice
const CantinaAudio := preload("res://scripts/cantina_audio.gd")
signal cantina_levels_changed(percent: int, suppress: bool, room_percent: int)
var _cantina_speaking := false
var voice_stealth_seen: bool = false
var voice_nyx_cloaked: bool = false
var display_ship: Node3D
var beams: Array[Dictionary] = []
var plasma_bolts: Array[PlasmaBolt] = []
var tachyon_beam: TachyonBeam
var cursor := Vector2(960, 540)
var fire_armed: bool = false
var settings_path := "" if DisplayServer.get_name() == "headless" else "user://settings.cfg"
var settings: Dictionary = {
	"graphics_quality": 1, "reduced_effects": false, "mute": false, "shake": true, "target_ranges": false,
	"hide_mission_target_text": true, "hide_training_target_text": false,
	"response": 1, "voice_volume": 70, "music_volume": AmbientMusic.DEFAULT_VOLUME,
	"crowd_volume": CantinaAudio.Crowd.DEFAULT_VOLUME,
	"pilot_keys": {}, "chase_camera": false
}
var _applied_graphics_quality: int = 1
var _applied_reduced_effects: bool = false
var telemetry: Array[float] = []
var last_frame_usec: int = 0
var profile_frames: bool = false
var slow_frames: Array[Dictionary] = []
var physics_cost_ms: float = 0.0
var fire_cost_ms: float = 0.0
var debris_cost_ms: float = 0.0
var automation: String = ""
var automated_session: bool = false
var automation_time: float = 0.0
var automation_stage: int = 0
var automation_failures: int = 0
var automation_realtime: bool = false
var automation_music: bool = false
var automation_music_peak: float = -200.0
var automation_ship: String = "rook"
var automation_primary: int = 0
var automation_sector: String = "ignis"
var automation_tour: int = 1
var automation_frost_damage_only: bool = false
var automation_frost_events: int = 0
var automation_hull_damage: float = 0.0
var automation_hazard: bool = false
var automation_saw_sweep: bool = false
var automation_saw_cloak: bool = false
var automation_voice_peak: float = -200.0
var pause_snapshot: float = 0.0
var screenshot_directory: String = ""

func _ready() -> void:
	player_probe.shape = player_probe_shape
	player_probe.collision_mask = 1 | FleetArt.PILOT_LAYER
	_build_environment()
	display_ship = FrontierArt.player_ship(cockpit_skin, gun_level_displayed)
	FleetArt.set_pristine(display_ship, true)
	display_ship.hide()
	add_child(display_ship)
	EncounterArt.warm_cache()
	CryoArt.warm_cache()
	VesperaArt.warm_cache()
	XyloArt.warm_cache()
	Asteroid.warm_cache()
	var planet_model: Node3D = LaunchApproach._planet_model()
	planet_model.free()
	planet_model = LaunchApproach._planet_model("cryo")
	planet_model.free()
	planet_model = LaunchApproach._planet_model("vespera")
	planet_model.free()
	planet_model = LaunchApproach._planet_model("xylo")
	planet_model.free()
	var mineral_model: Node3D = MineralPickup.create_model()
	mineral_model.free()
	sound = SynthAudio.new()
	add_child(sound)
	var layer := CanvasLayer.new()
	layer.layer = 2
	layer.name = "LiveHUDLayer"
	add_child(layer)
	hud = FlightHUD.new()
	hud.sunday_pay = sunday_pay
	hud.cockpit_livery = cockpit_livery
	layer.add_child(hud)
	var veil_layer := CanvasLayer.new()
	veil_layer.layer = 6
	add_child(veil_layer)
	veil_layer.add_child(passage_veil)
	passage_veil.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	passage_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	passage_veil.color = Color("#04091000")
	if OS.has_feature("android"):
		touch_controls = AndroidFlightControls.new()
		layer.add_child(touch_controls)
		hud.touch_controls = touch_controls
		touch_controls.aimed.connect(func(point: Vector2) -> void: cursor = point)
		touch_controls.commanded.connect(func(action: StringName) -> void:
			var command := InputEventAction.new()
			command.action = action
			command.pressed = true
			_unhandled_input(command))
	hud.flight = flight
	hud.credits_text = "Cosmic Conflict v%s\nCockpit artwork supplied by the project owner.\nVoices rendered with Kokoro-82M by hexgrad and Chatterbox-Turbo by Resemble AI.\nGenerated sound effects rendered with MOSS-SoundEffect v2.0 by OpenMOSS.\n\n" % ProjectSettings.get_setting("application/config/version") + FileAccess.get_file_as_string("res://assets/music/credits.txt") + "\n\n" + Engine.get_license_text() + "\n\n" + JSON.stringify(Engine.get_copyright_info(), "\t") + "\n\n" + JSON.stringify(Engine.get_license_info(), "\t")
	hud.launch_requested.connect(start_flight)
	hud.resume_requested.connect(resume_flight)
	hud.title_requested.connect(show_title)
	hud.opening_requested.connect(_play_starting_sequence)
	hud.prologue_requested.connect(_play_two_knocks_prologue)
	hud.quit_requested.connect(func() -> void: get_tree().quit())
	hud.setting_changed.connect(_change_setting)
	hud.mission_requested.connect(_request_new_campaign)
	hud.continue_requested.connect(_continue_campaign)
	hud.named_games_requested.connect(_open_named_games)
	hud.cargo_requested.connect(_open_hold)
	hud.port_requested.connect(_port_order)
	hud.hall_requested.connect(_show_hall_of_fame)
	hud.purchase_requested.connect(_market_purchase)
	hud.secondary_selected.connect(_select_secondary)
	hud.hangar_view_toggled.connect(_on_hangar_view_toggled)
	hud.hangar_camera_selected.connect(_select_hangar_camera)
	hud.station_tab_requested.connect(_on_station_tab_requested)
	hud.station_audio_created.connect(_bind_cantina)
	hud.depart_requested.connect(func() -> void: _open_sector_map(false))
	hud.sector_selected.connect(_choose_sector)
	hud.sector_cancelled.connect(func() -> void:
		if choosing_new_operation:
			show_title()
		elif not hud.station_history.is_empty():
			_station_back()
		else:
			hud.station_tab = "market"
			_show_market())
	hud.debug_action.connect(_debug_action)
	music = AmbientMusic.new()
	music.fault.connect(hud.show_message)
	add_child(music)
	computer_voice = ComputerVoice.new()
	computer_voice.speaking_changed.connect(_mix_dialogue)
	computer_voice.transmission_started.connect(func(id: String, seconds: float) -> void:
		if not settings["reduced_effects"]:
			interference.intercept(id, seconds, not settings["mute"]))
	computer_voice.boss_caption_changed.connect(func(speaker: String, caption: String) -> void:
		hud.radio_speaker = speaker
		hud.radio_caption = caption)
	computer_voice.fault.connect(hud.show_message)
	add_child(computer_voice)
	_load_settings()
	_parse_automation()
	# Cache keys include the graphics tier. On Android build a strip per
	# docked frame so that skip doesn't wait for two entire surface routes.
	if not OS.has_feature("android"):
		while terrain_warmup < VectorArt.TERRAIN_CACHE_CHUNKS:
			_warm_terrain_strip()
	if CompletionSequence.returning_from_cutscene:
		CompletionSequence.returning_from_cutscene = false
		if CompletionSequence.return_to_debrief:
			store = CampaignStore.new(normal_save_path)
			if FileAccess.file_exists(store.path) and store.load_game() == OK:
				campaign = store.state
				_show_market()
				return
	show_title()

func _warm_terrain_strip() -> void:
	var start := terrain_warmup * VectorArt.CHUNK_LENGTH
	VectorArt.terrain_chunk(start).free()
	VesperaArt.terrain_chunk(start, true).free()
	if start < GroundRoute.REJOIN and start + VectorArt.CHUNK_LENGTH > GroundRoute.FORK:
		VectorArt.terrain_chunk(start, true).free()
	terrain_warmup += 1

func _build_environment() -> void:
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/sky.gdshader")
	sky.sky_material = material
	environment.sky = sky
	environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	environment.glow_enabled = true
	environment.glow_bloom = 0.0
	environment.glow_hdr_threshold = 1.05
	environment.glow_intensity = 0.85
	environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	environment.fog_enabled = true
	environment.fog_light_color = HAZE["ignis"][0]
	environment.fog_density = HAZE["ignis"][1]
	environment.fog_sky_affect = 0.0
	var world_environment := WorldEnvironment.new()
	world_environment.environment = environment
	add_child(world_environment)
	high_sun_light.name = "HighTierSunLight"
	high_sun_light.rotation_degrees = Vector3(-48.0, 28.0, 0.0)
	high_sun_light.light_color = Color("#fff1dc")
	high_sun_light.light_energy = 0.58
	high_sun_light.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	high_sun_light.shadow_enabled = false
	high_sun_light.hide()
	add_child(high_sun_light)
	high_rim_light.name = "HighTierRimLight"
	high_rim_light.rotation_degrees = Vector3(-24.0, -142.0, 0.0)
	high_rim_light.light_color = Color("#74d4ff")
	high_rim_light.light_energy = 0.36
	high_rim_light.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
	high_rim_light.shadow_enabled = false
	high_rim_light.hide()
	add_child(high_rim_light)
	add_child(combat_lights)
	add_child(credit_hoops)
	camera = Camera3D.new()
	camera.fov = 78.0
	camera.near = 0.15
	camera.far = VectorArt.VIEW_DISTANCE
	add_child(camera)
	chase_camera = ChaseCamera.new()
	add_child(chase_camera)
	camera.add_child(surface_weather)
	for lamp: SpotLight3D in [headlamp, weapon_lamp]:
		camera.add_child(lamp)
		lamp.spot_range = 155
		lamp.spot_attenuation = 0.45
		lamp.spot_angle = 33
		lamp.shadow_enabled = false
		lamp.light_color = Color("#e4f4ff")
	headlamp.spot_angle = 29.0
	headlamp.spot_angle_attenuation = 2.15
	headlamp.spot_attenuation = 0.38
	headlamp.light_specular = 0.38
	headlamp.light_color = Color("#e8f0fa")
	headlamp.light_energy = 2.1
	headlamp.position = Vector3(0, -0.34, 0.28)
	headlamp.rotation_degrees.x = -3.2
	headlamp.hide()
	weapon_lamp.light_energy = 0
	camera.make_current()
	_build_cockpit()

func _build_cockpit() -> void:
	var layer := CanvasLayer.new()
	layer.name = "CockpitArtworkLayer"
	layer.layer = 1
	add_child(layer)
	layer.add_child(interference)
	cockpit_foredeck = TextureRect.new()
	cockpit_foredeck.name = "Foredeck"
	cockpit_foredeck.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	cockpit_foredeck.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	cockpit_foredeck.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(cockpit_foredeck)
	cockpit_foredeck.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var artwork := TextureRect.new()
	cockpit_artwork = artwork
	artwork.name = "CockpitArtwork"
	artwork.texture = preload("res://assets/cockpit_overlay.png")
	artwork.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	artwork.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	artwork.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(artwork)
	artwork.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cockpit_livery.shader = preload("res://shaders/cockpit_livery.gdshader")
	artwork.add_child(hull_plate_mount)
	hull_plate_mount.add_child(hull_plate)
	# The engraved face and its screw heads are rendered into the port
	# console. Register only the light from the lettering in the recess.
	hull_plate.position = Vector2(102, 688)
	hull_plate.rotation = deg_to_rad(-23)
	hull_plate.size = Vector2(118, 18)
	hull_plate.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hull_plate.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hull_plate.add_theme_font_size_override("font_size", 13)
	hull_plate.add_theme_color_override("font_shadow_color", Color("#02090df0"))
	hull_plate.add_theme_constant_override("shadow_offset_x", 0)
	hull_plate.add_theme_constant_override("shadow_offset_y", -1)
	hull_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	artwork.add_child(rotor_mount)
	rotor_mount.show_behind_parent = true
	for right in [false, true]:
		var rotor := Sprite2D.new()
		rotor.texture = preload("res://assets/guns/plasma_rotor.png")
		rotor.hframes = 8
		rotor.vframes = 4
		rotor.position = Vector2(1052 if right else 324, 528)
		rotor.flip_h = right
		rotor_mount.add_child(rotor)
		rotors.append(rotor)
	artwork.add_child(cabin_hazards)
	artwork.resized.connect(_place_cockpit_fittings)
	_place_cockpit_fittings()
	_set_cockpit("rook")

func _place_cockpit_fittings() -> void:
	var placement := CockpitInstruments.artwork_transform(cockpit_artwork.size)
	rotor_mount.transform = placement
	hull_plate_mount.transform = placement
	cabin_hazards.transform = placement

func _advance_rotors(delta: float, firing: bool) -> void:
	if not rotor_mount.visible:
		return
	rotor_speed = move_toward(rotor_speed, 1.8 if firing else 0.0, delta * (5.0 if firing else 2.2))
	rotor_phase = fposmod(rotor_phase + rotor_speed * delta, 1.0)
	for rotor in rotors:
		rotor.frame = floori(rotor_phase * rotor.hframes * rotor.vframes)

func _set_cockpit(ship: String, primary_level: int = 0) -> void:
	if ship_loss == null and not hangar_observation:
		$CockpitArtworkLayer.show()
	var skin: Dictionary = COCKPITS.get(ship, {})
	if skin.is_empty() and not ship.is_empty():
		push_error("No cockpit is defined for ship: " + ship)
		return
	var frame: Texture2D = skin.get("frame", preload("res://assets/cockpit_overlay.png"))
	var equipped: int = 0 if ship.is_empty() else primary_level
	var combined: Texture2D = GunAppearance.texture_for(frame, equipped)
	if combined == null:
		return
	cockpit_skin = ship
	cockpit_foredeck.texture = skin.get("deck")
	cockpit_artwork.material = null if skin.is_empty() else cockpit_livery
	hull_plate.visible = not skin.is_empty()
	if skin.is_empty():
		hull_plate.text = ""
	else:
		cockpit_livery.set_shader_parameter("enamel", skin.enamel)
		cockpit_livery.set_shader_parameter("stripe", skin.stripe)
		cockpit_livery.set_shader_parameter("trim_tex", skin.trim)
		cockpit_livery.set_shader_parameter("rail_light", Color.TRANSPARENT)
		hull_plate.text = String(CampaignState.SHIPS[ship].name).to_upper()
		var engraving: Color = skin.stripe.lerp(Color("#e6eef1"), 0.32)
		hull_plate.add_theme_color_override("font_color", engraving)
	cockpit_artwork.texture = combined
	gun_level_displayed = equipped
	rotor_mount.visible = equipped == 1
	if not rotor_mount.visible:
		rotor_speed = 0.0
		rotor_phase = 0.0
		for rotor in rotors:
			rotor.frame = 0
	if display_ship != null and display_ship.get_meta("player_hull", "") != ship:
		var pose: Transform3D = display_ship.global_transform
		var shown: bool = display_ship.visible
		display_ship.queue_free()
		display_ship = FrontierArt.player_ship(ship, equipped)
		FleetArt.set_pristine(display_ship, true)
		add_child(display_ship)
		display_ship.global_transform = pose
		display_ship.visible = shown
	elif display_ship != null and display_ship.get_meta("primary_level") != equipped:
		GunAppearance.fit_exterior(display_ship, ship, equipped)
	muzzle_points = PackedVector2Array([Vector2(488, 544), Vector2(888, 544)]) if cockpit_skin.is_empty() else GunAppearance.muzzle_points(equipped)
	_sync_flight_view()

func _build_world(training: bool = true) -> void:
	var sector: String = campaign.sector if not training and campaign != null else "ignis"
	var icy: bool = sector == "cryo"
	world = Node3D.new()
	if not training:
		world.transform = director.ground_course
		ground_branch = GroundBranch.new()
		ground_branch.boarding_cue.connect(_boarding_cue)
		ground_branch.sound_requested.connect(sound.play_cue)
		ground_branch.hull_knock.connect(_play_story_knock)
		ground_branch.battery_missile.connect(_launch_missile)
		ground_branch.sector = sector
		ground_branch.health_scale = campaign.health_multiplier()
		director.ground_route = ground_branch.route
	add_child(world)
	if sector == "thalassa":
		_create_ocean()
	if not training:
		ground_horizon = FrontierArt.horizon(sector) if FrontierArt.is_frontier(sector) else XyloArt.horizon() if sector == "xylo" else VesperaArt.horizon() if sector == "vespera" else VectorArt.ground_horizon(icy)
		world.add_child(ground_horizon)
		_bind_ocean(ground_horizon)
	next_ground_chunk = -VectorArt.CHUNK_LENGTH
	_stream_ground(0.0)
	for i in range(19 if training else 23):
		var travel: float = 190.0 + float(i) * 160.0
		var obstacle := DestructibleTower.new()
		obstacle.sector = sector
		obstacle.travel = travel
		obstacle.lane.x = -4.5 if i % 2 == 0 else 4.5
		obstacle.transform = FlightState.rail_frame(travel)
		obstacle.position += obstacle.basis * Vector3(obstacle.lane.x, -4, 0)
		if sector in ["vespera", "xylo", "thalassa", "kharon"]:
			obstacle.position.y = 4.5
		obstacle.fractured.connect(_tower_fractured)
		world.add_child(obstacle)
		towers.append(obstacle)
	for i in range(33 if training else 40):
		var target: RangeTarget = RangeTarget.new() if training else EnemyFighter.new()
		target.ground_pilot = camera
		target.training_flyby = training
		target.travel = 130.0 + float(i) * 91.0
		target.lane = Vector2(float(i % 3 - 1) * 4.4, float(i % 4) * 0.9 + 0.8)
		target.phase = float(i) * 1.7
		if target is EnemyFighter:
			target.sector = sector
			target.health_scale = campaign.health_multiplier()
		world.add_child(target)
		targets.append(target)
		if target is EnemyFighter:
			target.missile_requested.connect(_launch_missile)
	next_road_turret = 0
	for _i in range(13 if training else 16):
		_spawn_road_turret(sector, 1.0 if training else campaign.health_multiplier())
	targets.append_array(towers)
	if not training:
		if icy or sector == "kharon":
			for i in range(8):
				var ice: FallingIce = RuinFall.new() if sector == "kharon" else FallingIce.new()
				ice.travel = 560 + i * 390
				ice.branching = ground_branch != null
				ice.lane.x = -8.0 if i % 2 == 0 else 8.0
				ice.landed.connect(func(chunk: FallingIce) -> void:
					_spawn_breakup(chunk, true)
					if camera.global_position.distance_squared_to(chunk.global_position) < 160.0 * 160.0:
						sound.play_cue("ruin_landing" if chunk is RuinFall else "ice_landing"))
				var support := ice.support_model()
				world.add_child(support)
				FleetArt.add_pilot_hull(support)
				world.add_child(ice)
				falling_ice.append(ice)
				targets.append(ice)
		for i in range(5):
			var dish := RadarDish.new()
			dish.sector = sector
			dish.biological = sector == "xylo"
			dish.travel = 620.0 + i * 700.0
			dish.lane.x = -23.0 if i % 2 == 0 else 23.0
			dish.phase = i * 1.3
			world.add_child(dish)
			targets.append(dish)
		for i in range(8):
			if sector in ["vespera", "xylo", "thalassa", "kharon"]:
				continue
			if icy:
				var frost := FrostField.new()
				frost.phase = i * 1.1
				frost.terrain_mounted = true
				frost.position = VectorArt.ground_point(-6.5 if i % 2 == 0 else 6.5, 450 + i * 410)
				world.add_child(frost)
				frost_fields.append(frost)
				continue
			var vent := HeatVent.new()
			var travel: float = 450.0 + i * 410 + (50 if i == 4 else 0)
			vent.phase = i * 1.1
			vent.terrain_mounted = true
			vent.position = VectorArt.ground_point(-16.0 if i % 2 == 0 else 16.0, travel)
			world.add_child(vent)
			heat_vents.append(vent)
		if sector == "thalassa":
			for i in range(10):
				var lightning := StormLightning.new()
				lightning.site = i
				lightning.storm_seed = surface_events.random.randi()
				lightning.phase = i * 1.1
				lightning.position = FrontierArt.floor_point(-8 if i % 2 == 0 else 8, 460 + i * 320)
				lightning.aim_requested.connect(_storm_aim)
				lightning.contact.connect(_storm_contact)
				lightning.grounded.connect(_storm_grounded)
				world.add_child(lightning)
				lightning_fields.append(lightning)
		elif sector == "vespera":
			city_traffic = CityTraffic.new()
			world.add_child(city_traffic)
			for i in range(6):
				var travel: float = 500 + i * 560
				for route_index in range(2 if travel > GroundRoute.FORK and travel < GroundRoute.REJOIN else 1):
					var gate := CityLaserGate.new()
					gate.phase = i * 0.6
					gate.transform = GroundRoute.frame(travel) if route_index == 1 else FlightState.rail_frame(travel)
					world.add_child(gate)
					laser_gates.append(gate)
					targets.append_array(gate.emitters)
		elif sector == "xylo":
			burrow_serpent = BurrowSerpent.new()
			burrow_serpent.position = XyloArt.floor_point(XyloArt.SERPENT_BANK, XyloArt.SERPENT_TRAVEL)
			world.add_child(burrow_serpent)
			xylo_rovers = XyloRovers.new()
			world.add_child(xylo_rovers)
			for i in range(14):
				var field := XyloField.new()
				field.kind = XyloField.Kind.ACID if i < 8 else XyloField.Kind.SPORES
				var travel: float = 450 + i * 410 if i < 8 else 680 + (i - 8) * 490
				field.phase = i * 1.1
				field.position = XyloArt.floor_point(-6.5 if i % 2 == 0 else 6.5, travel)
				world.add_child(field)
				xylo_fields.append(field)
	if ground_branch != null:
		world.add_child(ground_branch)
		for turret in ground_branch.turrets:
			turret.missile_requested.connect(_launch_missile)
			turrets.append(turret)
			targets.append(turret)
		for tower in ground_branch.towers:
			tower.fractured.connect(_tower_fractured)
			towers.append(tower)
			targets.append(tower)

func start_flight() -> void:
	hud.fork_notice = ""
	hud.release_fire_hint = false
	computer_voice.stop_speech(true)
	computer_voice.pause_speech(false)
	is_campaign = false
	_apply_sector_light()
	god_mode = false
	zero_heat = false
	infinite_ammo = false
	one_hit_kill = false
	_set_cockpit("rook")
	_clear_stage()
	_build_world()
	flight = FlightState.new()
	director = FlightDirector.new()
	sequence = ""
	docked = false
	_apply_settings()
	hud.flight = flight
	hud.in_transit = false
	for target in targets:
		target.reset()
	_clear_beams()
	_clear_missiles()
	telemetry.clear()
	mode = Mode.FLIGHT
	display_ship.hide()
	cursor = get_viewport().get_visible_rect().size * 0.5
	fire_armed = false
	_set_pointer(true, true)
	hud.show_menu("flight", settings)
	sound.stop_all()
	sound.pause_sounds(false)
	_update_camera()
	hud.phase_title = "TRAINING // CANYON APPROACH"
	hud.objective = "DISABLE TURRETS / SHOOT OR EVADE MISSILES"
	hud.boss_fraction = -1.0
	_set_ground_environment(true)

func show_title() -> void:
	hud.reset_station()
	hud.title_cameras = false
	if mode == Mode.JUMP:
		_close_overlay()
	computer_voice.stop_speech(true)
	computer_voice.pause_speech(false)
	if mode != Mode.TITLE or station == null:
		_create_docked_station()
	if astra_overview == null:
		astra_overview = AstraOverview.new(station)
		station.add_child(astra_overview)
	# A title visit is a preview, not a docking event or a new checkpoint.
	is_campaign = false
	docked = false
	god_mode = false
	zero_heat = false
	infinite_ammo = false
	one_hit_kill = false
	sequence = ""
	mode = Mode.TITLE
	hud.in_transit = false
	_set_pointer(false)
	_set_ground_environment(false)
	_set_sky_planet_visibility(0.0)
	_reset_hangar_overview()
	_on_hangar_view_toggled(true)
	sound.stop_all()
	store = CampaignStore.new(normal_save_path)
	hud.can_resume = false
	hud.has_named_games = not store.slot_names().is_empty()
	hud.title_preview = ""
	if FileAccess.file_exists(store.path):
		var error: Error = store.load_game()
		if error == OK:
			campaign = store.state
			hud.can_resume = true
			var v := campaign.voyage
			var place := Atlas.name_for(v.system_id) if v.enabled else SectorCatalog.name_for(campaign.sector)
			var hull: String = CampaignState.SHIPS[campaign.ship].name if not campaign.ship.is_empty() else "On foot" if not v.work.registered else "Recovery pod"
			var phase := v.run.capitalize() if not v.run.is_empty() else "Docked" if campaign.phase == "market" else campaign.phase.capitalize()
			if v.work.grounded and v.run.is_empty():
				phase = "Grounded"
			hud.title_preview = "%s   /   %s   /   %s" % [place, hull, phase]
		else:
			push_warning(store.message)
			var recovery: Array[Dictionary] = [
				{"label": "START NEW OPERATION (CONFIRM REPLACEMENT)", "action": _request_new_campaign},
				{"label": "TRAINING / LEAVE SAVE UNCHANGED", "action": start_flight}]
			if hud.has_named_games:
				recovery.push_front({"label": "LOAD GAME", "action": _open_named_games})
			hud.show_notice("CAMPAIGN SAVE NEEDS ATTENTION", store.message + "\nThe existing file has not been replaced.", recovery)
			return
	# Frame the pilot's berthed hull (or grounded Rook) on the title screen.
	var has_ship := hud.can_resume and not campaign.ship.is_empty()
	_set_cockpit(campaign.ship if has_ship else "rook", campaign.primary_level if has_ship else 0)
	station.set_docked_view(true, cockpit_skin, gun_level_displayed)
	hud.show_menu("title", settings)
	if not computer_voice.failure_message.is_empty():
		hud.show_message(computer_voice.failure_message)
	elif not music.failure_message.is_empty():
		hud.show_message(music.failure_message)

func pause_flight() -> void:
	if mode != Mode.FLIGHT and not (mode == Mode.TRANSITION and not sequence.is_empty()):
		return
	resume_mode = mode
	hud.space_checkpoint = mode == Mode.FLIGHT and _can_checkpoint_space()
	if mode == Mode.FLIGHT:
		_save_space_progress()
	mode = Mode.PAUSE
	fire_armed = false
	_set_pointer(false)
	sound.pause_sounds(true)
	computer_voice.pause_speech(true)
	hud.show_menu("pause", settings)
	SynthAudio.play_ui(get_tree(), "pause_open")

func resume_flight() -> void:
	if mode != Mode.PAUSE:
		return
	mode = resume_mode
	fire_armed = false
	_set_pointer(true, true)
	sound.pause_sounds(false)
	computer_voice.pause_speech(false)
	hud.show_menu("flight", settings)
	SynthAudio.play_ui(get_tree(), "pause_resume")

func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_CLOSE_REQUEST] and not automated_session and automation.is_empty():
		pause_flight()

func _set_pointer(captured: bool, warp: bool = false) -> void:
	if touch_controls != null or automated_session or not automation.is_empty():
		return
	Input.mouse_mode = Input.MOUSE_MODE_CONFINED_HIDDEN if captured else Input.MOUSE_MODE_VISIBLE
	if warp:
		Input.warp_mouse(cursor)

func _input(event: InputEvent) -> void:
	if mode == Mode.INSTALL:
		if (event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_ESCAPE, KEY_SPACE, KEY_ENTER]) \
				or event.is_action_pressed("secondary") or event.is_action_pressed("ui_accept") or event.is_action_pressed("ui_cancel"):
			get_viewport().set_input_as_handled()
			_finish_installation()
		return
	if passage_veil.mouse_filter == Control.MOUSE_FILTER_STOP:
		get_viewport().set_input_as_handled()
		return
	if automated_session or not automation.is_empty() or (touch_controls != null and touch_controls.handle(event)):
		get_viewport().set_input_as_handled()

func _grant_test_credits() -> void:
	if not campaign.tour_result.is_empty():
		hud.show_message("CONTINUE THE TOUR BEFORE GRANTING TEST CREDITS")
		return
	var next := campaign.copy() if campaign.phase == "market" else campaign
	next.credits += 1000
	next.assisted = true
	var v := next.voyage
	var note := "DEVELOPER GRANT / +1,000 CR"
	if not v.work.registered:
		var gain := mini(5, v.Work.SIGNATURE - v.work.reputation)
		v.work.reputation += gain
		note += " / +%d REP" % gain
	elif v.enabled:
		var prior := v.reputation(v.system_id)
		v.change_standing(Atlas.faction(v.system_id), 5)
		note += " / +%d LOCAL STANDING" % (v.reputation(v.system_id) - prior)
	if campaign.phase == "market" and not _save_campaign(next, _grant_test_credits):
		return
	hud.show_message(note)

func _unhandled_input(event: InputEvent) -> void:
	if mode == Mode.INSTALL:
		return
	if mode == Mode.SHIFT and modal != null and modal.has_node("ShiftPause"):
		if PilotBindings.menu_cancel(event):
			_resume_shift()
			get_viewport().set_input_as_handled()
		return
	if mode in [Mode.EXPEDITION, Mode.HOLD, Mode.JUMP, Mode.SHIFT]:
		return
	if hud.mode == "pilot_keys":
		return
	if mode in [Mode.MARKET, Mode.TITLE, Mode.PAUSE, Mode.NAMED_GAMES, Mode.CAMPAIGN_COMPLETE]:
		if PilotBindings.menu_cancel(event):
			if hud.back_action.is_valid():
				hud.back_action.call()
			elif mode == Mode.MARKET and hud.mode in ["sector", "market", "station_menu"]:
				_station_back()
			elif mode == Mode.PAUSE and hud.mode == "pause":
				resume_flight()
			else:
				return
			get_viewport().set_input_as_handled()
			return
		if get_viewport().gui_get_focus_owner() is LineEdit:
			return
	if mode == Mode.TRANSITION and passage != null:
		var tap: bool = event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed
		if event is InputEventScreenTouch:
			tap = event.pressed and not event.canceled
		var accept := event.is_action_pressed("ui_accept") and PilotBindings.allow_ui_fallback(event)
		if tap and hud.transit_pause.has_point(event.position):
			pause_flight()
			get_viewport().set_input_as_handled()
			return
		if event.is_action_pressed("secondary") or accept or (tap and hud.transit_skip.has_point(event.position)):
			passage.skip_requested = true
			get_viewport().set_input_as_handled()
			return
	if is_campaign and mode == Mode.DEBUG and event is InputEventKey and event.pressed and not event.echo and (event.unicode == 43 or event.keycode in [KEY_PLUS, KEY_KP_ADD] or (event.keycode == KEY_EQUAL and event.shift_pressed)):
		_grant_test_credits()
		return
	if _hangar_controls_active() and event is InputEventKey and event.pressed and not event.echo:
		for idx in 4:
			if event.is_action_pressed("hangar_%d" % (idx + 1)):
				_select_hangar_camera(idx)
				hud.show_station_hangar(null if mode == Mode.TITLE else campaign, idx)
				return
	if mode == Mode.FLIGHT and is_campaign:
		if event.is_action_pressed("cargo_hold"):
			_open_hold()
			return
		for power: String in CampaignState.POWER_MODES:
			if event.is_action_pressed("power_" + power):
				if power == "shields" and flight.max_shields <= 0:
					hud.show_message("NO DEFLECTOR / PURCHASE SHIELDS AT A STATION")
					sound.play_cue("systems_denied")
					return
				var changed: bool = flight.power_mode != power
				flight.power_mode = power
				campaign.power_mode = power
				hud.show_message("REACTOR POWER / " + power.to_upper())
				if changed:
					sound.play_cue("avionics_switch")
					computer_voice.cancel_group("reactor")
					_voice_event("reactor_" + power)
				return
	if event.is_action_pressed("fullscreen"):
		var fullscreen: bool = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if fullscreen else DisplayServer.WINDOW_MODE_FULLSCREEN)
	elif event.is_action_pressed("graphics_cycle") and mode != Mode.NAMED_GAMES:
		_step_graphics_quality(1, true)
	elif event.is_action_pressed("graphics_down") and mode != Mode.NAMED_GAMES:
		_step_graphics_quality(-1, false)
	elif event.is_action_pressed("graphics_up") and mode != Mode.NAMED_GAMES:
		_step_graphics_quality(1, false)
	elif _hangar_controls_active() and event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		var step := -5.0 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 5.0
		hangar_zoom_fov = clampf(hangar_zoom_fov + step, 18.0, 96.0)
		_apply_hangar_camera()
	elif _hangar_controls_active() and event is InputEventMouseMotion and (event.button_mask & (MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_RIGHT)) != 0:
		hangar_look_offset.x = clampf(hangar_look_offset.x - event.relative.x * 0.0045, -1.35, 1.35)
		hangar_look_offset.y = clampf(hangar_look_offset.y - event.relative.y * 0.0038, -0.75, 0.75)
		_apply_hangar_camera()
	elif event.is_action_pressed("debug"):
		_toggle_debug()
	elif event.is_action_pressed("pause"):
		if mode == Mode.FLIGHT or (mode == Mode.TRANSITION and not sequence.is_empty()):
			pause_flight()
		elif mode == Mode.DEBUG:
			_debug_action("close")
	elif mode == Mode.FLIGHT and (event.is_action_pressed("throttle_up") or event.is_action_pressed("throttle_down")):
		var was_auto := flight.autopilot_active
		flight.change_throttle(1 if event.is_action_pressed("throttle_up") else -1)
		if was_auto:
			hud.show_message("THROTTLE OVERRIDE / AUTOPILOT OFF")
		sound.play_cue("avionics_switch")
	elif mode == Mode.FLIGHT and event.is_action_pressed("autopilot"):
		hud.show_message(flight.toggle_autopilot())
		sound.play_cue("avionics_switch" if flight.autopilot_fitted else "systems_denied")
	elif mode == Mode.FLIGHT and event.is_action_pressed("camera_view"):
		_change_setting("chase_camera", not bool(settings.chase_camera))
		sound.play_cue("avionics_switch")
	elif event.is_action_pressed("secondary") and mode == Mode.FLIGHT:
		fire_secondary()
	elif event.is_action_pressed("countermeasures") and mode == Mode.FLIGHT:
		deploy_countermeasures()
	elif event.is_action_pressed("barrel_roll") and mode == Mode.FLIGHT:
		var error := flight.request_barrel_roll()
		sound.play_cue("barrel_roll" if error.is_empty() else "systems_denied")
		hud.show_message(error if not error.is_empty() else "BARREL ROLL / EVASION ACTIVE")
		if error.is_empty():
			for parasite in parasites:
				if parasite.can_shake_off():
					parasite.shake_off()
					hud.show_message("CANOPY PARASITE DISLODGED")
	elif event.is_action_pressed("boss_intel") and mode == Mode.FLIGHT and boss != null and not boss.defeated():
		sound.play_cue("radar_ping")
		hud.show_message(boss.objective() if boss.modules_in_range() else "CLOSING / MODULES OUT OF RANGE")
		_voice_event("recon_" + boss.sector + ("_orbit" if boss.orbital else "_ground"))
	elif event.is_action_pressed("radar_range") and mode == Mode.FLIGHT:
		hud.sensors.cycle_range()
		sound.play_cue("radar_ping")
	elif event.is_action_pressed("heat_governor") and mode == Mode.FLIGHT:
		flight.heat_governor = not flight.heat_governor
		sound.play_cue("avionics_switch")
		hud.show_message("THERMAL GOVERNOR / AUTOMATIC BURSTS" if flight.heat_governor else "THERMAL GOVERNOR / MANUAL FIRE")
	elif event.is_action_pressed("shield_surge") and mode == Mode.FLIGHT:
		var shields_before := flight.shields
		hud.show_message(flight.request_shield_surge())
		sound.play_cue("shield_surge" if flight.shields > shields_before else "systems_denied")
	elif event.is_action_pressed("evade") and mode == Mode.FLIGHT:
		var error: String = flight.request_evasion()
		sound.play_cue("evade_shift" if error.is_empty() else "systems_denied")
		hud.show_message(error if not error.is_empty() else "EVASIVE SHIFT / PROJECTILE DEFLECTION ACTIVE")
	elif event is InputEventMouseMotion and mode == Mode.FLIGHT and automation.is_empty():
		cursor = event.position.clamp(Vector2.ZERO, get_viewport().get_visible_rect().size)

func _physics_process(delta: float) -> void:
	if mode == Mode.TRANSITION and not sequence.is_empty():
		_advance_sequence(delta)
		return
	if mode != Mode.FLIGHT:
		return
	if is_campaign and campaign.voyage.enabled:
		campaign.voyage.board.elapsed += delta
	if is_campaign and flight.hull <= 0.0:
		mode = Mode.TRANSITION
		_eject.call_deferred()
		return
	var physics_start: int = Time.get_ticks_usec()
	var viewport_size: Vector2 = get_viewport().get_visible_rect().size
	flight.aim = (cursor / viewport_size * 2.0 - Vector2.ONE).clamp(-Vector2.ONE, Vector2.ONE)
	var throttle_axis := roundi(Input.get_axis("throttle_down", "throttle_up"))
	if touch_controls != null:
		touch_controls.set_avionics(flight, boss != null and not boss.defeated())
		throttle_axis += touch_controls.throttle_axis()
	flight.hold_throttle(delta, throttle_axis)
	var timing_ground := is_campaign and campaign.phase == "ground" and campaign.timing_run()
	if timing_ground:
		# A controlled approach changes travel speed, not the selected throttle
		# or the course length. Only time actually spent flying goes on the slip.
		flight.speed = flight.cruise_speed * flight.throttle_percent * .01 * campaign.voyage.sunday.nell.pace()
	flight.strafe = Vector2(Input.get_axis("strafe_left", "strafe_right"), Input.get_axis("strafe_up", "strafe_down"))
	if touch_controls != null and touch_controls.stick_finger != -1:
		flight.strafe = touch_controls.stick
	flight.precision_hold = Input.is_action_pressed("precision_hold") or (touch_controls != null and touch_controls.holding_line())
	var held: bool = Input.is_action_pressed("primary") or (touch_controls != null and touch_controls.firing())
	if not held:
		fire_armed = true
	hud.release_fire_hint = held and not fire_armed
	var previous: Vector3 = camera.position
	var previous_overheats: int = flight.overheat_events
	var previous_vent: float = flight.overheat_remaining
	var previous_recharge: float = flight.recharge_delay
	var previous_shields: float = flight.shields
	var before_step := flight.elapsed
	var volleys: int = flight.advance(delta, held and fire_armed)
	if flight.training:
		if before_step < FlightState.TRAINING_HEAT_START and flight.training_heat_active():
			hud.objective = "INTERCEPT A MISSILE / USE SHORT BURSTS"
			hud.show_message("HEAT ONLINE / USE SHORT BURSTS" if touch_controls != null else "HEAT ONLINE / SHORT BURSTS OR [%s] AUTO" % PilotBindings.caption("heat_governor"))
		elif before_step < FlightState.TRAINING_HEAT_START - 5 and flight.elapsed >= FlightState.TRAINING_HEAT_START - 5:
			hud.objective = "HEAT TRAINING NEXT / PRACTICE SHORT BURSTS"
	if is_campaign and campaign.voyage.run.is_empty() and not campaign.flying_relief() and not automated_session and automation.is_empty():
		if campaign.phase == "ground" and flight.remaining_seconds() <= 18.0:
			computer_voice.start_boss_radio(campaign.sector, false)
		elif campaign.phase == "orbit" and mission_world != null and mission_world.remaining_enemies() <= MissionWorld.WAVE_SIZE:
			computer_voice.start_boss_radio(campaign.sector, true)
	_advance_rotors(delta, held and fire_armed and flight.overheat_remaining <= 0.0)
	if previous_vent > 0 and flight.overheat_remaining == 0:
		sound.play_cue("vent_ready")
		_voice_event("cooling")
	if previous_recharge > 0 and flight.recharge_delay == 0 and flight.shields > previous_shields:
		sound.play_cue("shield_regen")
		_voice_event("shields_regen")
	var shots: int = volleys * flight.primary_samples()
	if flight.overheat_events > previous_overheats:
		hud.show_message("PRIMARY OVERHEATED / TWO-SECOND VENT CYCLE")
		sound.play_cue("vent_overheat")
	if is_campaign:
		campaign.stats["shots"] += shots
		if ground_branch != null and campaign.phase == "ground":
			if ground_branch.route.advance(flight.distance, flight.fork_offset()):
				if timing_ground:
					campaign.voyage.sunday.nell.fork(ground_branch.route.selected, campaign.voyage.board.elapsed)
					hud.show_message("SHORTCUT / WATCH THE MARKER" if ground_branch.route.selected else "SAFE APPROACH / CONTROLLED PACE")
				else:
					hud.show_message("HAZARD ROUTE SELECTED / SUPPLIES AHEAD" if ground_branch.route.selected else "SAFE ROUTE SELECTED")
				sound.play_cue("patrol_gate")
				_voice_route(ground_branch.route.selected)
		if mission_world != null:
			mission_world.advance(delta, director.frame, flight.distance)
			_update_space_objective()
		var had_lock := is_instance_valid(director.tracked) and not director.tracked.destroyed and not director.tracked.expired
		director.advance(campaign.phase, delta, flight.distance, flight.elapsed, targets,
			flight.aim, flight.precision_hold, flight.autopilot_active or automated_session, flight.speed)
		if not had_lock and is_instance_valid(director.tracked):
			sound.play_cue("radar_ping")
		if campaign.first_rescue() or campaign.voyage.encounter == "defense" or line_escort != null:
			_advance_rescue_flight(delta)
		if line_escort != null:
			line_escort.advance(campaign, flight, mission_world, director.frame, delta)
			hud.objective = line_escort.prompt
	if not is_campaign or campaign.phase.begins_with("ground"):
		_stream_ground(flight.distance)
		if is_campaign:
			_stream_road_turrets(flight.distance)
	var canyon_contact := false
	if is_campaign and campaign.phase in ["ground", "ground_boss"] and campaign.sector in ["ignis", "cryo"]:
		canyon_contact = _limit_canyon_travel()
	_update_camera(false)
	if is_campaign and campaign.phase == "ground" and campaign.sector == "xylo":
		# Resolve the physical ship pose before targeting, weapon origins,
		# swept collisions, pickups and cockpit instruments sample the player.
		surface_events.advance(self, delta, to_global(previous), camera.global_position)
		camera.global_transform = surface_events.pilot_pose(camera.global_transform)
		_sync_flight_view()
		var claw := surface_events.effect
		_set_canopy_shade(claw.eclipse_strength(camera.global_position) if claw != null else 0.0)
	_advance_rock_fragments(delta, previous, camera.position)
	_advance_parasites(delta)
	if is_campaign and campaign.phase == "asteroids" and campaign.sector == "xylo" and campaign.voyage.run.is_empty():
		_guide_clinic(delta)
	for target in targets:
		if target is Asteroid or target is EggShip:
			continue
		target.animate(flight.elapsed)
		if target is EnemyFighter:
			if ground_branch == null or ground_branch.engages(target, flight.distance):
				target.advance(delta, camera.position, (camera.position - previous) / delta)
		elif target is PirateSkirmisher:
			target.advance(delta, camera.position, (camera.position - previous) / delta)
	for turret in turrets:
		if ground_branch == null or ground_branch.engages(turret, flight.distance):
			turret.advance(delta, camera.position, (camera.position - previous) / delta)
	for tower in towers:
		tower.advance(delta)
	if burrow_serpent != null and campaign.phase == "ground":
		burrow_serpent.advance(self, delta, to_global(previous), camera.global_position)
	if boss != null:
		var core_was_exposed := boss.core.unlocked
		boss.ocean_age = ocean_age + delta
		boss.advance(delta, camera.position, (camera.position - previous) / delta, flight.collision_radius, flight.speed)
		if boss.core.unlocked and not core_was_exposed and not boss.defeated():
			sound.play_cue("boss_breach")
		if boss.death_time < 0 and boss.rage_stage > 0:
			computer_voice.boss_hurt(boss.rage_stage + 1)
		var cloaked: bool = boss.cloak != null and boss.cloak.active() and boss.parts[0].unlocked and not boss.defeated()
		if cloaked and not voice_nyx_cloaked:
			sound.play_cue("cloak_engage")
			_voice_event("nyx_cloak")
		voice_nyx_cloaked = cloaked
	_check_obstacles(previous, camera.position, canyon_contact)
	if is_campaign:
		var collected := credit_hoops.advance(delta, to_global(previous), camera.global_position, campaign, flight)
		var belt_points := 0
		if mission_world != null and campaign.phase == "asteroids":
			belt_points = mission_world.collect_belt_hoops(delta, to_global(previous), camera.global_position, campaign, flight)
		if collected + belt_points > 0:
			var perfect := belt_points > 0 and mission_world.perfect_belt()
			var amount := collected + belt_points
			var unit := "PTS" if campaign.voyage.enabled else "CR"
			var notice := "HOOP / +%d %s" % [amount, unit]
			if perfect:
				notice = "PERFECT BELT / +%d %s / +%d BONUS PTS" % [amount, unit, MissionWorld.PERFECT_BELT_SCORE]
			hud.show_message(notice + (" / RETURN TO CENTER" if belt_points > 0 else ""))
			sound.play_cue("radar_ping" if campaign.voyage.enabled else "credit_%d" % maxi(collected, belt_points))
	_advance_missiles(delta, previous, camera.position)
	if is_campaign and flight.hull <= 0.0:
		flight.shots -= shots
		campaign.stats["shots"] -= shots
		shots = 0
		volleys = 0
	var fire_start: int = Time.get_ticks_usec()
	for _i in range(volleys):
		fire_primary()
	fire_cost_ms = float(Time.get_ticks_usec() - fire_start) / 1000.0
	_update_beams(delta)
	var debris_start: int = Time.get_ticks_usec()
	_advance_debris(delta)
	_advance_explosions(delta)
	debris_cost_ms = float(Time.get_ticks_usec() - debris_start) / 1000.0
	_advance_torpedoes(delta)
	_advance_plasma(delta)
	_advance_salvage(delta, previous, camera.position)
	_advance_thermal_hazards(delta, previous, camera.position)
	for frost in frost_fields:
		if frost.advance(delta, previous, camera.position) and _apply_pilot_damage("CRYO FROST", FrostField.DAMAGE):
			_apply_frost()
	_advance_ocean(delta)
	if not lightning_fields.is_empty():
		_advance_storm(delta, previous)
	if is_campaign and campaign.phase == "ground" and campaign.sector not in ["thalassa", "xylo"]:
		surface_events.advance(self, delta, to_global(previous), camera.global_position)
	for ice in falling_ice:
		if ice.advance(delta, previous, camera.position, flight.collision_radius):
			_solid_contact(ice.global_position.direction_to(camera.position), "FALLING RUIN" if ice is RuinFall else "FALLING ICE", FallingIce.DAMAGE)
	for gate in laser_gates:
		if gate.advance(delta, previous, camera.position, flight.collision_radius):
			if _apply_pilot_damage("CITY LASER GATE", CityLaserGate.DAMAGE):
				sound.play_cue("tripwire_contact")
	if city_traffic != null:
		city_traffic.advance(delta, flight.distance)
	if xylo_rovers != null:
		xylo_rovers.advance(delta)
	for field in xylo_fields:
		if field.advance(delta, previous, camera.position):
			if field.kind == XyloField.Kind.ACID:
				if _apply_pilot_damage("CORROSIVE GEYSER", XyloField.ACID_DAMAGE):
					sound.play_cue("acid_contact")
					_voice_event("xylo_acid")
			elif flight.apply_spores():
				hud.show_message("SPORE STATIC / RADAR ONLY / FLIGHT CONTROLS UNAFFECTED")
				sound.play_cue("spore_static")
				_voice_event("xylo_spores")
	if ground_branch != null and is_campaign and campaign.phase == "ground":
		for message in ground_branch.advance(delta, to_global(previous), camera.global_position, campaign, flight):
			hud.show_message(message)
		hud.objective = ground_branch.objective(flight.distance)
		hud.fork_notice = ground_branch.fork_notice(flight.distance, flight.fork_offset(), flight.speed)
		if timing_ground:
			_advance_watch()
	if mission_world != null and mission_world.advance_webs(delta, previous, camera.position, flight.collision_radius):
		if _apply_pilot_damage("LASER TRIPWIRE", LaserWeb.DAMAGE):
			sound.play_cue("tripwire_contact")
	_update_tachyon(held and fire_armed and flight.hull > 0 and flight.overheat_remaining <= 0)
	hud.cursor = cursor
	_update_contacts()
	if flight.overheat_events > previous_overheats:
		_voice_event("overheat")
	if retired_world != null and flight.elapsed > 2.0:
		retired_world.queue_free()
		retired_world = null
	if is_campaign and flight.hull <= 0.0:
		mode = Mode.TRANSITION
		_eject.call_deferred()
	elif line_escort != null and rescue_convoy.destroyed:
		mode = Mode.TRANSITION
		_retry_line.call_deferred()
	elif is_campaign and _phase_complete():
		mode = Mode.TRANSITION
		_finish_phase.call_deferred()
	elif _can_checkpoint_space():
		checkpoint_elapsed += delta
		if checkpoint_elapsed >= 8.0:
			checkpoint_elapsed = 0
			_save_space_progress()
	elif not is_campaign and flight.complete():
		mode = Mode.COMPLETE
		_set_pointer(false)
		sound.pause_sounds(true)
		hud.show_menu("complete", settings)
		SynthAudio.play_ui(get_tree(), "ground_victory")
	physics_cost_ms = float(Time.get_ticks_usec() - physics_start) / 1000.0

func _advance_watch() -> void:
	var watch := campaign.voyage.sunday.nell
	var now := campaign.voyage.board.elapsed
	var passes: int = watch.live.passes
	watch.advance(flight.distance, flight.offset, now)
	if passes == 0 and watch.live.passes == 1:
		hud.show_message("MISSED MARK / SECOND APPROACH / CLOCK RUNNING")
	if flight.distance >= GroundRoute.FORK - GroundRoute.WARNING_DISTANCE:
		hud.fork_notice = watch.guide(flight.distance, flight.offset, now)
	if watch.live.fork >= 0 and orbit_story_beat == 0 and now - watch.live.fork * .001 >= 1.:
		orbit_story_beat = 1
		_watch_call()

func _watch_call() -> void:
	var call: Array = SundayWatch.CALLS[campaign.sector]
	hud.story_speaker = String(call[1]).to_upper()
	hud.story_caption = call[2]
	hud.story_seconds = maxf(4., hud.story_caption.length() / 14.)
	if not automated_session and automation.is_empty():
		var seconds := computer_voice.sunday_line(call[0], call[1], call[2], "sunday_watch", campaign.voyage.sunday.nell.english)
		hud.story_seconds = maxf(hud.story_seconds, seconds)

func _line_radio(number: int) -> void:
	var cue: Array = SundayLine.RADIO[number] if number in SundayLine.RADIO else SundayLine.CALLS[campaign.sector].slice(1)
	hud.story_speaker = String(cue[0]).to_upper()
	hud.story_caption = cue[1]
	hud.story_seconds = maxf(4., hud.story_caption.length() / 14.)
	if not automated_session and automation.is_empty():
		var seconds := computer_voice.sunday_line(number, cue[0], cue[1], "sunday_line")
		hud.story_seconds = maxf(hud.story_seconds, seconds)

func _retry_line() -> void:
	var checkpoint := CampaignStore.new(store.path)
	if checkpoint.load_game() != OK or checkpoint.state.operation_id != campaign.operation_id \
			or checkpoint.state.sortie_id != campaign.sortie_id or not checkpoint.state.line_run():
		_save_error_line()
		return
	var next := checkpoint.state
	if next.voyage.sunday.jo.phase == SundayLine.Phase.RESCUE:
		next.voyage.sunday.jo.lost(next.voyage.sunday)
		next.voyage.sunday.flying = false
		next.phase = "market"
		next.settled_sortie_id = next.sortie_id
		next.last_result = "new"
		next.voyage.message = "Launch lost. The unloaded order is safe. Choose a rescue role again."
		if not _save_campaign(next, _retry_line):
			return
		_clear_stage()
		_resume_checkpoint()
		_on_station_tab_requested("sunday")
		return
	campaign = next
	_resume_checkpoint()

func _save_error_line() -> void:
	mode = Mode.SAVE_ERROR
	_set_pointer(false)
	hud.show_notice("CANNOT RESTART THE WATCH", "The flight checkpoint is unavailable. Your last save has not been changed.",
		[{"label":"RETRY", "action":_retry_line}, {"label":"TITLE", "action":show_title}])

func _phase_complete() -> bool:
	if campaign.phase == "orbit":
		if line_escort != null:
			return campaign.voyage.sunday.jo.covered and not rescue_convoy.destroyed
		if campaign.voyage.encounter == "trader" and not mineral_pickups.is_empty():
			return false
		return mission_world != null and mission_world.orbit_cleared()
	if boss != null:
		return boss.defeated()
	return flight.complete() and not surface_events.pilot_caught

func _space_threat() -> String:
	if mission_world != null and mission_world.pursuit != null:
		return mission_world.pursuit.title
	return campaign.voyage.threat.to_upper() if campaign.voyage.run == "skirmish" else "HOSTILES"

func _update_space_objective() -> void:
	if mission_world.mining:
		var loadout := "%d/%d" % [campaign.voyage.hold_used(), campaign.voyage.capacity(campaign.ship)]
		hud.objective = "SHOOT GOLD / FLY THROUGH ORE / HOLD " + loadout
	elif campaign.phase == "orbit":
		var count := mission_world.remaining_enemies()
		if not mission_world.encounter.is_empty():
			hud.objective = _intercept_objective(count)
			return
		var objective := "%s / %d LEFT" % [_space_threat(), count]
		if flight.elapsed < 6:
			hud.objective = objective + " / " + MissionWorld.DOGFIGHT_BRIEFS[campaign.sector]
		else:
			hud.objective = "%s / WAVE %d OF %d / CLEAR ALL SHIPS" % [objective, mission_world.wave_index, mission_world.wave_limit]

func _has_emp_charge() -> bool:
	return campaign.emp_launcher and (infinite_ammo or flight.ammo >= CampaignState.SECONDARIES.emp.ammo)

func _intercept_objective(count: int) -> String:
	var callsign := mission_world.callsign.to_upper()
	match mission_world.encounter:
		"trader":
			if count > 0:
				if _has_emp_charge():
					if campaign.selected_secondary != "emp":
						return "SELECT EMP TO DISABLE / KILL = MURDER"
					return "EMP WITHIN %d M TO DISABLE / KILL = MURDER" % CampaignState.Voyage.FREIGHTER_EMP_RANGE
				return "PURSUE %s / CIVILIAN / MURDER CHARGE" % callsign
			if not campaign.voyage.scoops:
				return "CARGO SCOOPS REQUIRED / LEAVING CARGO"
			var space := campaign.voyage.free_hold(campaign.ship)
			if space == 0:
				if touch_controls != null:
					return "HOLD FULL / PAUSE TO JETTISON"
				return "HOLD FULL / [%s] JETTISON OR LEAVE CARGO" % PilotBindings.caption("cargo_hold")
			if not mineral_pickups.is_empty():
				var cargo := mineral_pickups[0]
				return "FLY THROUGH CARGO / %d FREE / %ds LEFT" % [space, ceili(cargo.lifetime - cargo.age)]
			return "CARGO SECURED"
		"fugitive":
			return callsign + (" / WARRANT VERIFIED" if campaign.voyage.authorized() else " / NO WARRANT / MURDER CHARGE")
		"assassin":
			var mark := "TARGET DOWN" if 0 in mission_world.defeated else "ELIMINATE " + callsign
			return "%s / CLEAR ESCORTS / %d LEFT" % [mark, count]
		"defense":
			if campaign.voyage.defense_damage >= RescueConvoy.STATION_HULL:
				return "TENDER LOST / SURVIVE %d RAIDERS" % count
			return "GUARD %s / HULL %d%% / %d RAIDERS" % [callsign, RescueConvoy.STATION_HULL - campaign.voyage.defense_damage, count]
	return "PATROL / WAVE %d OF %d / %d RAIDERS LEFT" % [mission_world.wave_index, mission_world.wave_limit, count]

func _flight_view() -> Camera3D:
	return chase_camera if hud.chase_active else camera

func _sync_flight_view() -> void:
	if hud == null or display_ship == null or chase_camera == null:
		return
	# The original pilot pose still drives flight, collisions and weapons.
	# Launch, docking, ejection and the hangar retain their authored cameras.
	var flying := mode == Mode.FLIGHT or (mode == Mode.PAUSE and resume_mode == Mode.FLIGHT)
	if passage != null and (mode == Mode.TRANSITION or (mode == Mode.PAUSE and resume_mode == Mode.TRANSITION)):
		flying = true
	if mode in [Mode.DEBUG, Mode.NAMED_GAMES, Mode.HOLD]:
		flying = hud.chase_active
	var use_chase := flying and bool(settings.chase_camera) and not hangar_observation and ship_loss == null and not cockpit_skin.is_empty()
	if use_chase:
		var clock_offset := 0.0
		if passage != null:
			clock_offset = passage.clock if passage.kind == EncounterTransit.RETURN else passage.clock - passage.duration
		chase_camera.follow(camera, display_ship, flight, clock_offset)
		if not chase_camera.current:
			chase_camera.make_current()
		$CockpitArtworkLayer.hide()
	elif hud.chase_active:
		display_ship.hide()
		camera.make_current()
		if not hangar_observation and ship_loss == null:
			$CockpitArtworkLayer.show()
	hud.chase_active = use_chase

func _update_camera(apply_grip: bool = true) -> void:
	camera.transform = director.frame if is_campaign else FlightState.rail_frame(flight.distance)
	camera.position += camera.basis * Vector3(flight.offset.x, flight.offset.y, 0.0)
	camera.rotate_object_local(Vector3.FORWARD, -flight.offset.x * 0.007)
	camera.rotate_object_local(Vector3.FORWARD, flight.roll_bank(bool(settings["reduced_effects"]) or not bool(settings["shake"])))
	if bool(settings["shake"]):
		camera.rotate_object_local(Vector3.FORWARD, flight.evade_bank)
	if bool(settings["shake"]) and flight.damage_flash > 0.0:
		camera.position.y += sin(flight.elapsed * 70.0) * flight.damage_flash * 0.25
	if apply_grip and surface_events.pilot_caught:
		camera.global_transform = surface_events.pilot_pose(camera.global_transform)
	if approaching_boss != null and approaching_boss.convoy != null:
		approaching_boss.convoy.join_formation(director.transition_end, director.transition_duration - director.transition_time)
	_sync_flight_view()

func _limit_canyon_travel() -> bool:
	var frame := director.ground_course.affine_inverse() * director.frame
	var branching := ground_branch != null
	var icy := campaign.sector == "cryo"
	var requested := Vector3(flight.offset.x, flight.offset.y, 0)
	if VectorArt.canyon_clearance(frame * requested, branching, icy, flight.collision_radius) >= 0:
		return false
	# The route centre is clear. Find the last safe offset toward the requested
	# position instead of letting a held steering input push through the slope.
	var safe := Vector3(0, requested.y, 0)
	if VectorArt.canyon_clearance(frame * safe, branching, icy, flight.collision_radius) < 0:
		safe = Vector3.ZERO
	for _step in range(12):
		var middle := safe.lerp(requested, 0.5)
		if VectorArt.canyon_clearance(frame * middle, branching, icy, flight.collision_radius) >= 0:
			safe = middle
		else:
			requested = middle
	var correction := Vector2(safe.x, safe.y) - flight.offset
	canyon_normal = director.frame.basis * Vector3(correction.x, correction.y, 0).normalized()
	flight.offset = Vector2(safe.x, safe.y)
	return true

func _check_obstacles(previous: Vector3, current: Vector3, canyon_contact: bool = false) -> void:
	var query: PhysicsShapeQueryParameters3D = player_probe
	if not is_equal_approx(player_probe_shape.radius, flight.collision_radius):
		player_probe_shape.radius = flight.collision_radius
	query.transform = Transform3D(Basis.IDENTITY, previous)
	query.motion = current - previous
	# Pilot collision already includes the hull and all articulated attachments.
	var omitted: Array[RID] = waterline_rids.duplicate()
	if boss != null:
		omitted.append(boss.body.get_rid())
	query.exclude = omitted
	var space := get_world_3d().direct_space_state
	var fraction := space.cast_motion(query)
	var swept := not fraction.is_empty() and fraction[0] < 1.0
	query.transform.origin = previous.lerp(current, fraction[1]) if swept else current
	query.motion = Vector3.ZERO
	var contact := space.get_rest_info(query)
	if not contact.is_empty():
		var normal: Vector3 = contact.normal
		if normal.dot(current - previous) > 0 and swept:
			normal = -normal
		var safe: Vector3 = previous.lerp(current, fraction[0]) if swept else contact.point + normal * flight.collision_radius
		_solid_contact(normal, "HULL COLLISION", 18.0, normal * maxf(0, (safe - current).dot(normal)))
	elif canyon_contact:
		_solid_contact(canyon_normal, "CANYON WALL")
	elif swept:
		_solid_contact(current.direction_to(previous), "HULL COLLISION")

func _solid_contact(normal: Vector3, reason: String, damage: float = 18.0, separation := Vector3.ZERO) -> void:
	if flight.hull <= 0:
		return
	var frame := director.frame if is_campaign else FlightState.rail_frame(flight.distance)
	var local := frame.basis.inverse() * normal
	var correction := frame.basis.inverse() * separation
	var limits := Vector2(flight.lateral_limit, FlightState.CORRIDOR.y)
	flight.offset = (flight.offset + Vector2(correction.x, correction.y)).clamp(-limits, limits)
	if is_campaign and campaign.phase == "orbit":
		director.frame.origin += frame.basis.z * correction.z
	var direction := Vector2(local.x, local.y)
	if direction.length_squared() < 0.04:
		# A nose-on strike has no lateral normal. Peel off toward open corridor.
		direction = Vector2(-signf(flight.offset.x), 0.65 if flight.offset.y < 0.5 * FlightState.CORRIDOR.y else -0.65)
	if not flight.rebound(direction):
		if not separation.is_zero_approx():
			_update_camera()
		return
	if is_campaign and campaign.phase == "orbit":
		director.contact_turn = Vector2(-flight.contact_direction.x * 0.18, flight.contact_direction.y * 0.15)
	_update_camera()
	if _apply_pilot_damage(reason, damage, true) and not automation.is_empty():
		print("AUTOMATION_IMPACT phase=%s distance=%.2f offset=%s" % [campaign.phase if is_campaign else "training", flight.distance, flight.offset])

func _apply_pilot_damage(reason: String, damage: float = 18.0, direct_hull: bool = false) -> bool:
	if god_mode:
		return false
	var previous_hull: float = flight.hull
	var previous_shields: float = flight.shields
	var previous_multiplier: int = campaign.combo_multiplier() if is_campaign else 1
	var damaged: bool = flight.impact(reason, damage, direct_hull)
	if damaged:
		if previous_shields > 0 and flight.shields <= 0:
			sound.play_cue("shield_empty")
		elif flight.hull < previous_hull or direct_hull:
			sound.play_cue("hull_impact")
		else:
			sound.play_cue("shield_hit")
	if damaged and flight.fractured_panes(flight.hull) > flight.fractured_panes(previous_hull):
		sound.play_glass_break()
	_refresh_cabin_hazards(0.0)
	if not automation.is_empty():
		automation_hull_damage += maxf(0, previous_hull - flight.hull)
	if is_campaign and flight.hull < previous_hull:
		campaign.hull_damage += previous_hull - flight.hull
		campaign.break_combo()
		if previous_multiplier > 1:
			sound.play_cue("streak_lost")
			hud.show_message("HULL DAMAGE / COMBAT STREAK RESET")
	if damaged and is_campaign and flight.hull > 0:
		if flight.hull <= flight.max_hull * 0.25 and previous_hull > flight.max_hull * 0.25:
			sound.play_cue("hull_critical")
			_voice_event("hull_critical")
		elif previous_shields > 0 and flight.shields <= 0:
			if campaign.line_run():
				_line_radio(25)
			else:
				_voice_event("shields_empty")
		elif flight.hull < previous_hull:
			_voice_event("streak_break" if previous_multiplier > 1 else "hull_damage")
	return damaged

func _voice_event(event: String) -> bool:
	if computer_voice == null or automated_session or not automation.is_empty():
		return false
	return computer_voice.say(event)

func _boarding_cue(id: String) -> void:
	var line: Dictionary = computer_voice.boarding_lines[id]
	var who := String(computer_voice.story_speakers[line.speaker]).to_upper()
	if campaign != null and campaign.voyage.enabled:
		if line.speaker == "lark":
			who = "VANGUARD RELAY · LARK"
		elif line.speaker == "vale":
			who = "CAPT. VALE · VANGUARD"
	hud.story_speaker = who
	hud.story_caption = line.text
	hud.story_seconds = maxf(4, line.text.length() / 13.0)
	if not automated_session and automation.is_empty():
		computer_voice.say_boarding(id)

func _play_story_knock() -> void:
	sound.play_cue("bulkhead_knock")

func _advance_rescue_flight(delta: float) -> void:
	if is_instance_valid(rescue_convoy):
		rescue_convoy.advance(delta, director.frame, campaign.rescue_method == "detour")
		var stopped := rescue_convoy.intercept(missiles)
		if stopped != null:
			var beam := Discharge.channel(Color("#75f8bd"), 0.47, Discharge.Shape.TRACER)
			Discharge.align(beam, rescue_convoy.to_global(RescueConvoy.GUARD_PORT), stopped.global_position)
			_add_flash(beam, 0.15)
			_spawn_burst(stopped.global_position, -stopped.direction)
			sound.play_cue("tracking_jam")
	if campaign.voyage.encounter == "defense" or line_escort != null:
		return
	if campaign.phase == "orbit" and campaign.sector == "cryo":
		if orbit_story_beat == 0 and flight.elapsed >= 9:
			orbit_story_beat = 1
			_boarding_cue("cryo_count")
		elif orbit_story_beat == 1 and flight.elapsed >= 14:
			orbit_story_beat = 2
			_boarding_cue("cryo_quiet")
	elif campaign.phase == "asteroids" and campaign.sector == "kharon":
		if orbit_story_beat < 3 and flight.elapsed >= 2 + 5.0 * orbit_story_beat:
			_boarding_cue(["kharon_one", "kharon_two", "kharon_three"][orbit_story_beat])
			orbit_story_beat += 1

func _voice_route(hard: bool) -> bool:
	if computer_voice == null or automated_session or not automation.is_empty() or (is_campaign and campaign.flying_relief()):
		return false
	return computer_voice.say_route(hard)

func _apply_frost() -> void:
	if flight.apply_frost():
		sound.play_cue("frost_contact")
		if not automation.is_empty():
			automation_frost_events += 1
		hud.show_message("FROST / STEERING DAMPED FOR 2s / DASH REMAINS AVAILABLE" if flight.frost_slowdown else "FROST IMPACT / STEERING UNCHANGED")
		if flight.frost_slowdown:
			_voice_event("frost_hit")

func _weapon_direction(origin: Vector3, reach := 490.0) -> Vector3:
	if hud.chase_active:
		return chase_camera.sight_direction(camera, origin, cursor, reach)
	return camera.project_ray_normal(cursor)

func fire_primary() -> void:
	var high_gfx := int(settings.get("graphics_quality", 1)) >= 2
	var night := is_campaign and campaign != null and campaign.sky_quarter == 3
	var origin: Vector3 = camera.project_ray_origin(cursor)
	var direction := _weapon_direction(origin)
	if not settings["reduced_effects"] and (night or high_gfx):
		weapon_lamp.look_at(camera.global_position + direction, camera.global_basis.y)
		weapon_lamp.light_color = PrimaryArt.TINT[flight.primary_level]
		weapon_lamp.light_energy = (7.2 if night else 4.0) if high_gfx else 5.0
	else:
		weapon_lamp.light_energy = 0.0
	if flight.primary_level == 2:
		_trace_tachyon(true)
		sound.play_cue("gun_tachyon")
		return
	var end: Vector3 = origin + direction * 490.0
	var query := PhysicsRayQueryParameters3D.create(origin, end, 7)
	query.collide_with_areas = true
	var result: Dictionary = get_world_3d().direct_space_state.intersect_ray(query)
	if not result.is_empty():
		end = result["position"]
		if flight.primary_level == 0:
			_strike(result, flight.weapon_damage)
	var origins: PackedVector3Array = _primary_origins()
	if flight.primary_level == 1:
		for muzzle in origins:
			var bolt := PlasmaBolt.new()
			bolt.position = muzzle
			bolt.direction = (end - muzzle).normalized()
			bolt.impacted.connect(func(hit: Dictionary) -> void: _strike(hit, 1))
			add_child(bolt)
			plasma_bolts.append(bolt)
		sound.play_cue("gun_quad")
		return
	for muzzle in origins:
		var beam := PrimaryArt.segment(0)
		Discharge.align(beam, muzzle, end)
		_add_flash(beam, 0.07)
	sound.play_cue("gun_pulse")

func _primary_origins() -> PackedVector3Array:
	if hud.chase_active:
		return chase_camera.muzzle_origins()
	var origins := PackedVector3Array()
	for point in muzzle_points:
		var screen: Vector2 = CockpitInstruments.artwork_transform(get_viewport().get_visible_rect().size) * point
		origins.append(camera.project_ray_origin(screen) + camera.project_ray_normal(screen) * 3.5)
	return origins

func _advance_plasma(delta: float) -> void:
	for i in range(plasma_bolts.size() - 1, -1, -1):
		plasma_bolts[i].advance(delta)
		if not plasma_bolts[i].active:
			plasma_bolts[i].queue_free()
			plasma_bolts.remove_at(i)

func _update_tachyon(firing: bool) -> void:
	if flight.primary_level != 2 or not firing:
		if tachyon_beam != null:
			tachyon_beam.hide()
		return
	if tachyon_beam == null:
		tachyon_beam = TachyonBeam.new()
		add_child(tachyon_beam)
	tachyon_beam.update_path(_primary_origins(), _trace_tachyon(false))

func _tachyon_contact(origin: Vector3, direction: Vector3, excluded: Array[RID]) -> Dictionary:
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var right: Vector3 = direction.cross(camera.global_basis.y).normalized()
	var up: Vector3 = right.cross(direction).normalized()
	var query := PhysicsRayQueryParameters3D.new()
	query.collision_mask = 7
	query.collide_with_areas = true
	query.hit_from_inside = true
	query.exclude = excluded
	var nearest: Dictionary = {}
	var distance: float = INF
	# All aperture rays share the nearest obstruction; clear edges cannot bypass cover.
	for i in range(17):
		var angle: float = (i - 1) * TAU / 16.0
		var offset: Vector3 = Vector3.ZERO if i == 0 else (right * cos(angle) + up * sin(angle)) * TachyonBeam.RADIUS
		query.from = origin + offset
		query.to = query.from + direction * TachyonBeam.RANGE
		var hit: Dictionary = space.intersect_ray(query)
		if not hit.is_empty():
			var point: Vector3 = hit["position"]
			var depth: float = (point - origin).dot(direction)
			if depth < distance:
				nearest = hit
				distance = depth
	return nearest

func _trace_tachyon(damaging: bool, check_escort := false) -> Vector3:
	var origin: Vector3 = camera.project_ray_origin(cursor)
	var direction := _weapon_direction(origin, TachyonBeam.RANGE)
	var end: Vector3 = origin + direction * TachyonBeam.RANGE
	var excluded: Array[RID] = []
	var hit: bool = false
	while true:
		var contact: Dictionary = _tachyon_contact(origin, direction, excluded)
		if contact.is_empty():
			break
		var collider: Object = contact["collider"]
		var penetrable: bool = (collider is EnemyFighter and not collider.heavy) or collider is PirateSkirmisher
		if damaging:
			contact["direction"] = direction
			hit = _strike(contact, flight.weapon_damage, false, false) or hit
		if not penetrable:
			if check_escort:
				hud.friendly_aim = collider == rescue_convoy
			# An aperture edge can stop the beam. Keep all four muzzles aimed
			# along the reticle ray and use that contact's depth for the cutoff.
			var point: Vector3 = contact["position"]
			end = origin + direction * maxf(0.0, (point - origin).dot(direction))
			break
		excluded.append(contact["rid"])
	if damaging and hit:
		_record_weapon_hit()
	return end

func _disarm_primary() -> void:
	if tachyon_beam != null:
		tachyon_beam.hide()
	for bolt in plasma_bolts:
		bolt.dangerous = false

func _record_weapon_hit() -> void:
	flight.hits += 1
	flight.hit_flash = 0.1
	if is_campaign:
		campaign.stats["hits"] += 1

func _strike(result: Dictionary, damage: int, secondary_hit: bool = false, record_hit: bool = true) -> bool:
	var collider: Object = result["collider"]
	var at: Vector3 = result["position"]
	if collider is RescueConvoy and not collider.destroyed and is_campaign:
		var remaining: int = collider.max_damage - collider.damage
		var station := campaign.voyage.encounter == "defense" or line_escort != null
		collider.apply_damage(damage * 8 if station else damage)
		_confirm_impact(result, remaining, collider.destroyed)
		_spawn_breakup(collider, collider.destroyed)
		sound.play_cue("hazard_alert")
		if campaign.voyage.enabled:
			if station:
				campaign.voyage.defense_damage = collider.damage
			else:
				campaign.voyage.escort_damage = collider.damage
			hud.show_message(campaign.escort_hit(collider.destroyed))
			if campaign.escort_lost():
				hud.phase_title = "ESCORT LOST / SURVIVE TO RETRY"
			if line_escort == null:
				_checkpoint_escort_hit()
		else:
			campaign.break_combo()
			hud.show_message("ESCORT LOST / POINT DEFENSE OFFLINE" if collider.destroyed else "FRIENDLY FIRE / WATCH YOUR AIM")
		return false # Intercept the shot without awarding accuracy or a hostile kill.
	if collider is BurrowEye:
		if collider.destroyed or collider.collision_layer == 0:
			return false
		if record_hit:
			_record_weapon_hit()
		var before: int = collider.armor
		var blinded: bool = collider.receive_hit(before if one_hit_kill else damage)
		_confirm_impact(result, before, blinded)
		if blinded:
			hud.show_message("BOTH EYES DARK / PULL UP" if burrow_serpent.state == BurrowSerpent.State.FALLING else "ONE EYE DARK / SECOND BEAM ACTIVE")
		return true
	if collider is Piledriver:
		if collider.destroyed: return false
		if record_hit: _record_weapon_hit()
		var armor_before: int = collider.armor
		var disabled: bool = collider.receive_hit(collider.armor if one_hit_kill else damage)
		_confirm_impact(result, armor_before, false)
		hud.show_message("WALKER DISABLED" if disabled else "WALKER ARMOR / %d" % collider.armor)
		return true
	if collider is FallingIce:
		if collider.destroyed or collider.expired:
			return false
		if record_hit:
			_record_weapon_hit()
		var previous_armor: int = collider.armor
		var shattered: bool = collider.receive_hit(damage)
		_spawn_breakup(collider, shattered)
		_confirm_impact(result, previous_armor, shattered)
		if shattered:
			hud.show_message("RUIN BLOCK SHATTERED / SIDE LANE CLEAR" if collider is RuinFall else "FALLING ICE SHATTERED / SIDE LANE CLEAR")
		return true
	if collider is GateEmitter:
		if collider.destroyed:
			return false
		if record_hit:
			_record_weapon_hit()
		var previous_armor: int = collider.armor
		var killed: bool = collider.receive_hit(maxi(damage, collider.armor) if one_hit_kill else damage)
		_spawn_breakup(collider, killed)
		_confirm_impact(result, previous_armor, killed)
		if killed:
			sound.play_cue("tracking_jam")
			hud.show_message("SIDE GATE EMITTER DISABLED / CENTER LANE REMAINS CLEAR")
		return true
	if collider is RangeTarget and not collider.destroyed:
		if (collider is EnemyFighter or collider is PirateSkirmisher) and collider.expired:
			return false
		if collider is BossPart and not collider.unlocked:
			sound.play_cue("shield_block")
			hud.show_message(boss.target_hint(collider) if boss != null else "TARGET SHIELDED")
			return false
		if collider is Asteroid and collider.indestructible:
			sound.play_contact(ImpactSpray.Surface.STONE)
			hud.show_message("IRON-CORE ASTEROID / EVADE, CANNOT BE DESTROYED")
			return false
		if collider is EnemyFighter and collider.has_directional_shield():
			if secondary_hit:
				collider.stun()
				stunned_gunships += 1
				sound.play_cue("tracking_jam")
				hud.show_message("GUNSHIP STUNNED / SHIELD DISABLED")
			elif collider.shield_blocks(camera.global_position):
				sound.play_cue("shield_block")
				collider.flash_shield(at, result.get("direction", camera.global_position.direction_to(at)))
				blocked_primary_hits += 1
				hud.show_message("DIRECTIONAL SHIELD / FLANK, WAIT FOR BANK, OR USE SECONDARY")
				return false
		if record_hit:
			_record_weapon_hit()
		var applied_damage: int = maxi(damage, collider.armor) if one_hit_kill and is_campaign else damage
		if collider is EggShip and collider.protected_brood and is_campaign and not campaign.escort_lost() and campaign.rescue_method != "detour":
			campaign.rescue_method = "detour"
			sound.play_cue("hazard_alert")
			hud.objective = "FOLLOW THE CLINIC BOAT / OUTSIDE PASSAGE"
			_boarding_cue("xylo_detour")
		var previous_armor: int = collider.armor
		var had_skipped: bool = collider is EnemyFighter and collider.skipped
		var was_interrupted: bool = collider is BossTurret and collider.interrupted
		var killed: bool
		if collider is BossPart and collider.biological:
			result = ImpactSpray.skin_contact(collider, result, result.get("direction", camera.global_position.direction_to(at)))
			at = result["position"]
		if collider is DestructibleTower:
			killed = collider.receive_hit_at(applied_damage, at, result.get("direction", camera.global_position.direction_to(at)))
		else:
			killed = collider.receive_hit(applied_damage)
		if collider is EnemyFighter and collider.skipped and not had_skipped:
			sound.play_cue("cloak_engage")
		elif collider is BossTurret and collider.interrupted and not was_interrupted:
			sound.play_cue("tracking_jam")
		if collider is BossPart and collider.get_parent() == boss and collider.armor < previous_armor and not boss.defeated():
			computer_voice.boss_hurt(1)
		_confirm_impact(result, previous_armor, killed)
		if not collider is DestructibleTower and (killed or ImpactSpray.surface_for(collider) != ImpactSpray.Surface.FLESH):
			_spawn_breakup(collider, killed)
		if killed:
			flight.destroyed += 1
			if collider is GroundTurret:
				flight.turrets_destroyed += 1
			if collider is DestructibleTower:
				flight.towers_destroyed += 1
			if is_campaign:
				if campaign.phase == "orbit" and collider is EnemyFighter and mission_world != null:
					mission_world.register_defeat(collider)
				if campaign.voyage.enabled:
					_drop_wreckage(collider, at)
				elif campaign.phase in ["ground", "orbit", "asteroids"] and not (collider is Asteroid and collider.fragment):
					credit_hoops.drop_from_hit(at, director.frame.basis, director if campaign.phase == "ground" else null, flight, campaign.sector)
				if collider is Asteroid:
					_resolve_asteroid(collider, false)
				elif collider is EggShip:
					campaign.stats["eggs"] += 1
					if collider.infested:
						var hatchling := CanopyParasite.new()
						hatchling.launch(camera, at, -0.13 if parasites.size() % 2 == 0 else 0.19, settings["reduced_effects"])
						parasites.append(hatchling)
						hud.show_message("BROOD EGG RUPTURE / CANOPY PARASITE")
					elif collider.cargo:
						_spawn_mineral(collider.global_position, true)
				elif collider is WebNode:
					campaign.stats["webs"] += 1
					sound.play_cue("tracking_jam")
					hud.show_message("LASER WEB DISARMED")
				elif collider is RadarDish:
					campaign.stats["radars"] += 1
					var jammed: int = 0
					for turret in turrets:
						if not turret.destroyed and turret.travel >= collider.travel and turret.travel <= collider.travel + RadarDish.JAM_RANGE:
							turret.jam_tracking(RadarDish.JAM_DURATION)
							jammed += 1
					sound.play_cue("tracking_jam")
					hud.show_message("RADAR DESTROYED / %d DOWNSTREAM TURRETS JAMMED FOR 12s" % jammed)
				elif collider is PirateSkirmisher:
					campaign.stats["guardians" if collider.biological else "pirates"] += 1
					campaign.stats["enemies"] += 1
					_award_combat_kill(PirateSkirmisher.BOUNTY)
					hud.show_message("GUARDIAN DISABLED" if collider.biological else "PIRATE DISABLED")
				elif collider is EnemyFighter and collider.merchant:
					campaign.break_combo() # Civilian traffic never counts as a hostile kill.
				elif collider is BossPart:
					if boss != null and collider.get_parent() == boss and boss.defeated() and boss.death_time < 0:
						_award_combat_kill(120)
						var bounty: int = boss.recon_bounty()
						if bounty > 0:
							sound.play_cue("patrol_survey")
							hud.show_message("INTACT TRACKING DATA RECOVERED")
						campaign.stats["bosses"] += 1
						_start_boss_destruction()
					elif boss == null or boss.death_time < 0:
						if collider is BossRadar:
							campaign.stats["radars"] += 1
							_clear_thermal_sweeps()
						var explosion := DestructionEffect.new()
						explosion.reduced = settings["reduced_effects"]
						explosion.source = collider
						explosion.size = 4.0 if collider is BossTurret or collider is ThermalEmitter else 6.0
						add_child(explosion)
						explosions.append(explosion)
						if boss != null:
							hud.show_message(boss.destruction_notice(collider))
				else:
					campaign.stats["enemies"] += 1
					_award_combat_kill(25 if collider is GroundTurret else 35 if collider is EnemyFighter and collider.has_directional_shield() else 20)
			if not (collider is BossPart and collider.biological):
				_spawn_burst(at, result.get("normal", Vector3.ZERO))
		return true
	elif collider is EnemyMissile and collider.receive_hit():
		if record_hit:
			_record_weapon_hit()
		flight.interceptions += 1
		if flight.training_heat_active() and flight.overheat_remaining <= 0:
			hud.objective = "MISSILE INTERCEPTED / KEEP HEAT BELOW 100%"
		_voice_event("interception")
		_spawn_burst(at, -collider.direction)
		_confirm_impact(result, 0, true)
		return true
	return false

func _guide_clinic(delta: float) -> void:
	if flight.hull <= 0:
		return
	if is_instance_valid(rescue_convoy):
		if rescue_convoy.escort(delta, director.frame, flight, parasites.is_empty()):
			if campaign.voyage.enabled:
				campaign.combat_score += 100
				sound.play_cue("patrol_rescue")
				hud.show_message("CLINIC BOAT ESCORTED / +100 PTS")
			else:
				campaign.reward(100)
				sound.play_cue("credit_100")
				hud.show_message("CLINIC BOAT ESCORTED / +100 CR")
	if not parasites.is_empty():
		for parasite in parasites:
			if parasite.can_shake_off() and flight.evade_cooldown <= 0.000001:
				hud.objective = "ROLL NOW / SHAKE PARASITE LOOSE" if touch_controls != null else "[%s] ROLL NOW / SHAKE PARASITE LOOSE" % PilotBindings.caption("barrel_roll")
				return
		hud.objective = "CANOPY PARASITE / ROLL BEFORE A BITE"
	elif not is_instance_valid(rescue_convoy):
		hud.objective = "DODGE EGG SHIPS / GOLD CARGO / GUARDIANS RETALIATE IF ATTACKED"
	elif rescue_convoy.destroyed:
		hud.objective = "RESCUE FAILED / SURVIVE THE BELT TO RETRY"
	elif rescue_convoy.escorted:
		hud.objective = "CLINIC ESCORT COMPLETE / SPARE RED BROOD"
	elif rescue_convoy.wing_light != null and rescue_convoy.wing_light.visible:
		hud.objective = "CLINIC / HOLD GREEN RING %.1fs / +100 %s" % [RescueConvoy.ESCORT_DURATION - rescue_convoy.formation_time, "PTS" if campaign.voyage.enabled else "CR"]
	elif campaign.rescue_method == "detour":
		hud.objective = "FOLLOW THE CLINIC BOAT / OUTSIDE PASSAGE"
	else:
		hud.objective = "GUIDE THE CLINIC BOAT / SPARE RED BROOD / RAIDERS ARE HOSTILE"

func _advance_parasites(delta: float) -> void:
	if parasites.is_empty():
		return
	var audible := false
	var shade := 0.0
	for i in range(parasites.size()-1, -1, -1):
		var hatchling := parasites[i]
		var glass_was_intact := not hatchling.breached
		var airborne := hatchling.age < CanopyParasite.LEAP
		var bites := hatchling.advance(delta)
		if airborne and hatchling.gripping() and not hatchling.breached and not combat_lights.reduced:
			sound.play_cue("contact_flesh")
		if glass_was_intact and hatchling.breached and not hatchling.finished():
			if hatchling.made_hole:
				sound.play_glass_break()
			computer_voice.panic_at_breach()
		if bites > 0 and flight.hull > 0:
			_apply_pilot_damage("CANOPY PARASITE", flight.max_hull * CanopyParasite.HULL_FRACTION * bites / CanopyParasite.BITES, true)
		audible = audible or hatchling.gripping()
		shade = maxf(shade, hatchling.shadow_strength())
		if hatchling.finished():
			hatchling.hide()
			hatchling.queue_free()
			parasites.remove_at(i)
	_set_canopy_shade(shade)
	sound.set_parasite_audible(audible)

func _clear_parasites() -> void:
	if not parasites.is_empty():
		_set_canopy_shade(0.0)
	for hatchling in parasites:
		hatchling.hide()
		hatchling.queue_free()
	parasites.clear()
	if camera != null:
		for pane in camera.get_children():
			if pane.is_in_group(&"punctured_canopy"):
				camera.remove_child(pane)
				pane.queue_free()
	if sound != null:
		sound.set_parasite_audible(false)

func _vacuum_effects() -> bool:
	return is_campaign and campaign.phase in ["orbit", "orbit_boss", "asteroids", "docking"]

func _confirm_impact(result: Dictionary, previous_armor: int, destroyed: bool) -> void:
	var target: Node3D = result["collider"]
	var at: Vector3 = result["position"]
	var toward_pilot := at.direction_to(camera.global_position)
	if toward_pilot.is_zero_approx():
		toward_pilot = camera.global_basis.z
	var normal: Vector3 = result.get("normal", Vector3.ZERO)
	if normal.is_zero_approx():
		normal = toward_pilot
	var surface := ImpactSpray.surface_for(target)
	if target is RangeTarget and not target.destroyed:
		var skin_normal := normal if target is BossPart and target.biological else Vector3.ZERO
		var contact: Dictionary = target.mark_impact(at, result.get("direction", -toward_pilot),
			surface == ImpactSpray.Surface.FLESH, previous_armor, _vacuum_effects(), skin_normal)
		at = contact.get("position", at)
		normal = contact.get("normal", normal)
	if surface != ImpactSpray.Surface.FLESH:
		var flash_color := Color("#ffc073") if surface == ImpactSpray.Surface.HULL else Color("#d5ac91")
		combat_lights.flash(at + normal.normalized() * 1.05, flash_color, 16.0, 0.24, 3.0)
	if target is BossPart and target.biological:
		target.last_blood_contact = target.to_local(at)
		target.last_blood_normal = (target.global_basis.transposed() * normal).normalized()
	if impact_sprays.size() >= ImpactSpray.MAX_BURSTS:
		impact_sprays.pop_front().queue_free()
	var spray := ImpactSpray.new()
	add_child(spray)
	var size := clampf(at.distance_to(camera.global_position) / 100.0, 1.0, 2.0)
	var host := target.get_parent() as BossEncounter if target is BossPart else null
	spray.build(at, normal.normalized(), surface, size, settings["reduced_effects"], host)
	if host == null:
		spray.spray_material.set_shader_parameter(&"orbital", _vacuum_effects())
	impact_sprays.append(spray)
	if destroyed:
		sound.play_destruction(surface)
	else:
		sound.play_contact(surface)

func _award_combat_kill(base_credits: int) -> void:
	var previous_multiplier: int = campaign.combo_multiplier()
	campaign.record_combat_kill(base_credits)
	if campaign.combo_multiplier() > previous_multiplier:
		hud.show_message("COMBAT STREAK %dX / PROTECT YOUR HULL" % campaign.combo_multiplier())
		sound.play_cue("streak_gain")
		_voice_event("streak_ten" if campaign.combo_multiplier() == 4 else "streak_gain")

func _drop_wreckage(target: RangeTarget, at: Vector3) -> void:
	if target is EnemyFighter and target.merchant:
		_release_freight(target.global_position)
		return
	if not (target is EnemyFighter or target is PirateSkirmisher or target is GroundTurret or target is RadarDish or target is DestructibleTower):
		return
	if campaign.phase == "orbit" and mission_world != null and mission_world.orbit_cleared():
		return # The jump out starts immediately after the last kill.
	var chance := 0.65 if target is PirateSkirmisher or (target is EnemyFighter and target.heavy) else 0.36
	if salvage_rng.randf() > chance:
		return
	if campaign.phase == "ground":
		# Debris from a ground target can fall below the canyon floor. Project
		# it into the same reachable flight lane as a supply cache.
		var local := director.ground_course.affine_inverse() * at
		var distance := maxf(-local.z, flight.distance + flight.speed * 0.65)
		if distance >= FlightState.GROUND_DISTANCE:
			return
		var frame := GroundRoute.frame(distance) if director.ground_route != null and director.ground_route.selected else FlightState.rail_frame(distance)
		var offset := frame.affine_inverse() * local
		at = director.ground_course * MissionWorld.CreditHoops.surface_pose(frame, offset, campaign.sector).origin
	_spawn_mineral(at, false, "scrap")

func _resolve_asteroid(rock: Asteroid, from_blast: bool) -> void:
	if rock.fragment:
		return
	_spawn_rock_fragments(rock)
	campaign.stats["asteroids"] += 1
	if from_blast:
		campaign.stats["chain_rocks"] += 1
	if rock.mineral:
		_spawn_mineral(rock.global_position, false, "ore", rock.deposit_id)
	if rock.volatile:
		var blast := VolatileBlast.new()
		blast.position = rock.global_position
		blast.detonated.connect(_detonate_volatile)
		add_child(blast)
		volatile_blasts.append(blast)
		sound.play_cue("volatile_ignite")
		hud.show_message("VOLATILE CORE IGNITED / CLEAR THE BLAST ZONE")

func _release_freight(at: Vector3) -> void:
	# Eject along the approach so a careful pilot can line up multiple
	# canisters in one pass. A resumed wreck retains its bearing and age.
	var direction := camera.global_position.direction_to(at)
	var side := camera.global_basis.x
	flight.autopilot_active = false
	for i in campaign.voyage.loot.size():
		var good := campaign.voyage.loot[i]
		if campaign.voyage.canisters.has(good):
			var pod: Dictionary = campaign.voyage.canisters[good]
			var pickup := _spawn_mineral(camera.to_global(Vector3(pod.x, pod.y, pod.z)), false, good)
			pickup.age = pod.age
			pickup.lifetime = pod.lifetime
			continue
		var offset := direction * (i * 4.8) + side * (1.1 if i % 2 else -1.1)
		_spawn_mineral(at + offset, false, good)
	var notice := "STEER TO THE CARGO" if campaign.voyage.scoops else "CARGO SCOOPS NOT FITTED"
	hud.show_message(("PIRACY / CREW SAFE / " if campaign.voyage.merchant_disabled else "MANUAL FLIGHT / ") + notice)
	sound.play_cue("radar_ping")

func _spawn_mineral(at: Vector3, biological: bool = false, good := "ore", deposit_id := -1) -> MineralPickup:
	if mineral_pickups.size() >= MAX_MINERAL_PICKUPS:
		mineral_pickups[0].queue_free()
		mineral_pickups.pop_front()
		hud.show_message("SALVAGE CLOUD FULL / OLDEST CORE DISPERSED")
	var pickup := MineralPickup.new()
	pickup.biological = biological
	pickup.good = "scrap" if biological else good
	pickup.deposit_id = deposit_id
	if is_campaign and campaign.voyage.enabled:
		pickup.lifetime = MineralPickup.CARGO_LIFETIME
	pickup.position = at
	add_child(pickup)
	mineral_pickups.append(pickup)
	return pickup

func _detonate_volatile(blast: VolatileBlast) -> void:
	if not is_campaign:
		return
	if not blast.pilot_checked:
		blast.pilot_checked = true
		if camera.global_position.distance_to(blast.global_position) <= VolatileBlast.PILOT_RADIUS:
			_apply_pilot_damage("VOLATILE BLAST", VolatileBlast.DAMAGE)
	for target in targets.duplicate():
		if not target is Asteroid or target.destroyed or target.indestructible:
			continue
		var distance: float = target.global_position.distance_to(blast.global_position)
		if distance <= VolatileBlast.ROCK_RADIUS + target.collision_radius():
			if target.receive_hit(target.armor):
				flight.destroyed += 1
				_spawn_breakup(target, true)
				_resolve_asteroid(target, true)
	sound.play_destruction(ImpactSpray.Surface.STONE)

func _advance_salvage(delta: float, previous_pilot: Vector3, pilot: Vector3) -> void:
	for i in range(volatile_blasts.size() - 1, -1, -1):
		volatile_blasts[i].advance(delta, pilot)
		if volatile_blasts[i].complete():
			volatile_blasts[i].queue_free()
			volatile_blasts.remove_at(i)
	if is_campaign and flight.hull <= 0:
		return
	for i in range(mineral_pickups.size() - 1, -1, -1):
		var pickup: MineralPickup = mineral_pickups[i]
		var full := is_campaign and campaign.voyage.enabled and campaign.voyage.free_hold(campaign.ship) <= 0
		var unfitted := pickup.needs_scoops() and not campaign.voyage.scoops
		if pickup.needs_scoops():
			# A fitted pilot may open the hold and jettison a stack mid-pass.
			if full or unfitted:
				pickup.lifetime = minf(pickup.lifetime, pickup.age + (2.5 if unfitted else 8.0))
			else:
				pickup.lifetime = MineralPickup.CARGO_LIFETIME
		if full and not pickup.full_notified and pickup.global_position.distance_to(pilot) < MineralPickup.TRACTOR_RANGE:
			pickup.full_notified = true
			hud.show_message("HOLD FULL / SALVAGE LEFT BEHIND")
		if pickup.advance(delta, previous_pilot, pilot, is_campaign and campaign.tractor, not full and not unfitted) and is_campaign:
			_recover_cargo(pickup)
		if not pickup.active:
			if pickup.needs_scoops():
				campaign.voyage.loot.erase(pickup.good)
				campaign.voyage.canisters.erase(pickup.good)
			pickup.queue_free()
			mineral_pickups.remove_at(i)

func _recover_cargo(pickup: MineralPickup) -> void:
	var recovered := "NUTRIENT CARGO" if pickup.biological else "MINERAL CORE"
	if campaign.voyage.enabled:
		if campaign.voyage.add_cargo(campaign.ship, pickup.good, 1) == 0:
			return
		if pickup.deposit_id >= 0 and mission_world != null and mission_world.mining:
			mission_world.defeated.append(pickup.deposit_id)
			campaign.voyage.mined()
		var cargo_name: String = CampaignState.Voyage.GOODS[pickup.good][0]
		recovered = "+1 %s / HOLD %d/%d" % [cargo_name.to_upper(), campaign.voyage.hold_used(), campaign.voyage.capacity(campaign.ship)]
	campaign.collect_mineral()
	if flight.max_shields > 0 and (pickup.good == "ore" or pickup.biological):
		var charge := clampf(flight.max_shields - flight.shields, 0, MineralPickup.SHIELD_CHARGE)
		flight.shields += charge
		recovered += " / +%d SHIELDS" % roundi(charge) if charge >= 0.5 else " / SHIELDS FULL"
	hud.show_message(recovered)
	sound.play_cue("salvage_nutrient" if pickup.biological else "salvage_mineral")

func _clear_salvage() -> void:
	for pickup in mineral_pickups:
		pickup.queue_free()
	mineral_pickups.clear()
	for blast in volatile_blasts:
		blast.queue_free()
	volatile_blasts.clear()
	if hud != null:
		hud.salvage_contacts.clear()
		hud.blast_warning = false

func _start_thermal_sweep(emitter: ThermalEmitter) -> void:
	if mode != Mode.FLIGHT or not thermal_sweeps.is_empty():
		return
	var sweep := ThermalSweep.new()
	sweep.emitter = emitter
	sweep.aim = Basis.looking_at((camera.global_position - emitter.global_position).normalized(), Vector3.UP)
	add_child(sweep)
	thermal_sweeps.append(sweep)
	sound.play_cue("thermal_charge")
	hud.show_message("THERMAL SWEEP CHARGING / DODGE VERTICALLY OR DESTROY THE PROJECTOR")

func _advance_thermal_hazards(delta: float, previous_pilot: Vector3, pilot: Vector3) -> void:
	var extra_heat: float = 0.0
	for vent in heat_vents:
		var was_erupting := vent.erupting(vent.age)
		extra_heat += vent.advance(delta, previous_pilot, pilot)
		if not was_erupting and vent.erupting(vent.age) and vent.global_position.distance_squared_to(pilot) < 100.0 * 100.0:
			sound.play_cue("vent_eruption")
	for i in range(thermal_sweeps.size() - 1, -1, -1):
		var sweep: ThermalSweep = thermal_sweeps[i]
		var was_charging := sweep.age < ThermalSweep.WARNING
		if sweep.advance(delta, previous_pilot, pilot, flight.collision_radius):
			extra_heat += ThermalSweep.HEAT
			if _apply_pilot_damage("THERMAL SWEEP", ThermalSweep.DAMAGE):
				sound.play_cue("thermal_contact")
		if was_charging and sweep.beam.visible and not sweep.complete():
			sound.play_cue("thermal_discharge")
		if sweep.complete():
			sweep.queue_free()
			thermal_sweeps.remove_at(i)
	if extra_heat > 0.0 and flight.add_external_heat(extra_heat):
		hud.show_message("EXTERNAL HEAT OVERLOAD / TWO-SECOND VENT CYCLE")
		sound.play_cue("vent_overheat")

func _spawn_breakup(source: Node3D, destroyed: bool) -> void:
	if source is Asteroid:
		if rock_debris.size() >= 8:
			rock_debris[0].queue_free()
			rock_debris.pop_front()
		var rocks := RockBreakup.new()
		add_child(rocks)
		rocks.build(source, destroyed)
		rock_debris.append(rocks)
		return
	if debris.size() >= 6:
		debris[0].queue_free()
		debris.pop_front()
	var effect := BreakupEffect.new()
	add_child(effect)
	effect.orbital = _vacuum_effects()
	var large_part: bool = source is BossPart and destroyed
	effect.build(source, destroyed, VectorArt.AMBER if source is GroundTurret or source is BossEncounter else VectorArt.CYAN,
		256 if large_part else 96, 3.2 if large_part else 2.6, 9.0 if large_part else 5.0)
	debris.append(effect)

func _advance_debris(delta: float) -> void:
	for i in range(impact_sprays.size() - 1, -1, -1):
		var spray := impact_sprays[i]
		spray.advance(delta)
		if spray.age >= ImpactSpray.LIFETIME:
			spray.queue_free()
			impact_sprays.remove_at(i)
	for i in range(rock_debris.size() - 1, -1, -1):
		rock_debris[i].advance(delta)
		if rock_debris[i].complete():
			rock_debris[i].queue_free()
			rock_debris.remove_at(i)
	for i in range(debris.size() - 1, -1, -1):
		debris[i].advance(delta)
		if debris[i].complete():
			debris[i].queue_free()
			debris.remove_at(i)

func _clear_debris() -> void:
	for spray in impact_sprays:
		spray.queue_free()
	impact_sprays.clear()
	for effect in rock_debris:
		effect.queue_free()
	rock_debris.clear()
	for fragment in rock_fragments:
		targets.erase(fragment)
		fragment.queue_free()
	rock_fragments.clear()
	for effect in debris:
		effect.queue_free()
	debris.clear()

func _spawn_rock_fragments(parent: Asteroid) -> void:
	for i in range(3):
		if rock_fragments.size() >= MAX_ROCK_FRAGMENTS:
			var oldest: Asteroid = rock_fragments.pop_front()
			oldest.destroyed = true
			oldest.collision_layer = 0
			oldest.hide()
			targets.erase(oldest)
			oldest.queue_free()
			hud.show_message("FRAGMENT CLOUD FULL / OLDEST CHUNK DISPERSED")
		var chunk := Asteroid.new()
		chunk.fragment = true
		chunk.glacial = parent.glacial
		chunk.radius = parent.radius * 0.42
		chunk.variant = (parent.variant + i) % AsteroidArt.VARIANTS
		chunk.phase = parent.phase + i * 2.1
		var direction := Vector3(cos(i * TAU / 3 + parent.phase), 0.4 * sin(i * 2.1 + 0.3), sin(i * TAU / 3 + parent.phase)).normalized()
		if parent.deposit_id >= 0 and parent.mineral:
			# A mining charge splits the vein outwards. A short-range shot
			# still risks a collision, but a clean shot leaves a scoop lane.
			var frame := parent.course * FlightDirector.asteroid_frame(parent.travel)
			var side := signf((frame.affine_inverse() * parent.global_position).x)
			var angle := (i - 1) * 1.24 + sin(parent.phase) * 0.21
			direction = frame.basis * Vector3(side * cos(angle), sin(angle), 0.1).normalized()
		chunk.routed = true
		chunk.course_position = parent.global_position + direction * parent.radius * 0.5
		chunk.fragment_velocity = direction * (6 + i * 1.5)
		add_child(chunk)
		chunk.spin_rate *= 2.2
		rock_fragments.append(chunk)
		targets.append(chunk)

func _advance_rock_fragments(delta: float, previous_pilot: Vector3, pilot: Vector3) -> void:
	for i in range(rock_fragments.size() - 1, -1, -1):
		var chunk: Asteroid = rock_fragments[i]
		var before: Vector3 = chunk.global_position
		chunk.fragment_age += delta
		if not chunk.destroyed:
			chunk.animate(chunk.fragment_age)
			chunk.global_position += chunk.fragment_velocity * delta
			var nearest: Vector3 = Geometry3D.get_closest_point_to_segment(Vector3.ZERO, previous_pilot - before, pilot - chunk.global_position)
			if mode == Mode.FLIGHT and nearest.length() <= flight.collision_radius + chunk.collision_radius():
				var normal := nearest.normalized()
				if nearest.length_squared() < 0.0001:
					normal = ((chunk.global_position - before) - (pilot - previous_pilot)).normalized()
				_solid_contact(normal, "ASTEROID FRAGMENT")
				chunk.receive_hit(chunk.armor)
				_spawn_breakup(chunk, true)
		if chunk.destroyed or chunk.fragment_age >= Asteroid.FRAGMENT_LIFETIME:
			chunk.collision_layer = 0
			targets.erase(chunk)
			chunk.queue_free()
			rock_fragments.remove_at(i)

func _start_boss_destruction() -> void:
	if boss.death_time >= 0:
		return
	interference.cancel()
	computer_voice.boss_destroyed()
	boss.begin_destruction()
	_clear_thermal_sweeps()
	var effect := DestructionEffect.new()
	effect.reduced = settings["reduced_effects"]
	effect.source = boss
	effect.size = 27.0 if boss.orbital else 22.0
	effect.fracture_requested.connect(func() -> void:
		if is_instance_valid(boss):
			if not boss.core.biological:
				combat_lights.flash(boss.global_position + Vector3.UP * 8, Color("#ff944a"), 88, 1.3, 6.0)
			var fragments := BreakupEffect.new()
			add_child(fragments)
			fragments.orbital = boss.orbital
			fragments.build(boss, true, VectorArt.AMBER, 1024, 4.0, 14.0)
			debris.append(fragments)
			sound.play_destruction(ImpactSpray.surface_for(boss.core)))
	add_child(effect)
	explosions.append(effect)
	sound.play_cue("boss_collapse")

func _clear_thermal_sweeps() -> void:
	for sweep in thermal_sweeps:
		sweep.queue_free()
	thermal_sweeps.clear()
	hud.thermal_warning = false

func _advance_storm(delta: float, previous: Vector3) -> void:
	var glow := 0.0
	var source := Vector3.UP
	var cloud := Vector3.ZERO
	var endpoint := Vector3.ZERO
	for field in lightning_fields:
		field.reduced = settings["reduced_effects"]
		field.ocean_age = ocean_age
		field.pilot_radius = 0.0 if flight.roll_remaining > 0.0 or god_mode else flight.collision_radius
		if field.advance(delta, previous, camera.global_position):
			if _apply_pilot_damage("STORM LIGHTNING", flight.hull + flight.shields):
				_storm_blast(camera.global_position - camera.global_basis.z * 3.0, 5.0)
		var brightness := field.cloud_brightness() * (1.0 - smoothstep(180.0, field.VIEW_RANGE, field.global_position.distance_to(camera.global_position)))
		if brightness > glow:
			glow = brightness
			cloud = field.to_global(field.paths[0][0])
			endpoint = field.to_global(field.paths[0][-1])
			source = camera.global_position.direction_to(cloud)
	var sky: ShaderMaterial = get_world_3d().environment.sky.sky_material
	sky.set_shader_parameter("storm_direction", source)
	sky.set_shader_parameter("storm_glow", glow)
	if ocean_material != null:
		ocean_material.set_shader_parameter("storm_direction", source)
		ocean_material.set_shader_parameter("storm_glow", glow)
		if glow > 0.0:
			ocean_material.set_shader_parameter("storm_cloud", cloud)
			ocean_material.set_shader_parameter("storm_contact", endpoint)

func _storm_aim(field: StormLightning, cycle: int) -> void:
	# A leader picks a vicinity during warning. The actual discharge ray can
	# miss a moving fighter or be intercepted by another object on the way down.
	var kind := posmod(cycle + field.site + field.storm_seed, 4)
	if kind == 0:
		return
	var best := 125.0 * 125.0
	var candidates: Array = get_tree().get_nodes_in_group(&"offshore_platforms") if kind == 1 else towers if kind == 2 else targets
	for candidate in candidates:
		if candidate.is_queued_for_deletion() or not candidate.is_visible_in_tree():
			continue
		var at: Vector3
		if candidate is OffshorePlatform:
			at = candidate.to_global(Vector3.UP * 2.0)
		elif candidate is RangeTarget and not candidate.destroyed:
			if kind == 3 and (not candidate is EnemyFighter or candidate.expired):
				continue
			at = candidate.aim_point()
		else:
			continue
		var distance := field.global_position.distance_squared_to(at)
		if distance < best:
			best = distance
			field.landing = field.to_local(at) + Vector3.DOWN

func _storm_grounded(at: Vector3) -> void:
	combat_lights.flash(at + Vector3.UP * 4, Color("#a7caff"), 82.0, 0.43, 7.0)
	if camera.global_position.distance_to(at) < 360.0:
		sound.play_thunder()

func _storm_contact(body: CollisionObject3D, at: Vector3, direction: Vector3) -> void:
	# Weather kills never enter the player's weapon-hit and bounty pipeline.
	if body is OffshorePlatform:
		if body.collision_layer == 0:
			return
		_spawn_breakup(body, true)
		body.collision_layer = 0
		body.hide()
		_storm_blast(at, 10.0, body)
	elif body is DestructibleTower:
		if body.receive_hit_at(body.armor, at, direction):
			_storm_blast(at, 4.5, body)
	elif body is EnemyFighter or body is GroundTurret or body is RadarDish:
		if body.receive_hit(body.armor):
			_spawn_breakup(body, true)
			_storm_blast(at, 5.5, body)
	elif ground_branch != null and body == ground_branch.patrol.storm_hull:
		var patrol := ground_branch.patrol
		_spawn_breakup(patrol.carrier, true)
		_storm_blast(at, 5.5, body)
		hud.show_message(patrol.lose_carrier(campaign))

func _storm_blast(at: Vector3, radius: float, target: Node3D = null) -> void:
	var blast := DestructionEffect.new()
	blast.reduced = settings["reduced_effects"]
	blast.position = at
	blast.size = radius
	add_child(blast)
	explosions.append(blast)
	if target != null:
		sound.play_destruction(ImpactSpray.surface_for(target))
	else:
		sound.play_thunder()

func _tower_fractured(tower: DestructibleTower) -> void:
	var effect := BreakupEffect.new()
	add_child(effect)
	effect.build(tower.fracture_source(), true, VectorArt.AMBER, 192, 3.0, 6.0)
	debris.append(effect)
	var blast := DestructionEffect.new()
	blast.reduced = settings["reduced_effects"]
	blast.position = tower.fracture_point()
	combat_lights.flash(blast.position + Vector3.UP * 2, Color("#ffaf68"), 33, 0.72, 4.5)
	blast.size = 4.0
	add_child(blast)
	explosions.append(blast)
	sound.play_cue("tower_fracture")

func _advance_explosions(delta: float) -> void:
	combat_lights.advance(delta)
	for i in range(explosions.size() - 1, -1, -1):
		explosions[i].advance(delta)
		if explosions[i].complete():
			explosions[i].queue_free()
			explosions.remove_at(i)

func fire_secondary() -> void:
	if not is_campaign or not campaign.owns_secondary(campaign.selected_secondary):
		sound.play_cue("systems_denied")
		hud.show_message("NO SECONDARY STATION / FIT ONE AT ASTRA MARKET")
		return
	var weapon: String = campaign.selected_secondary
	var cost: int = CampaignState.SECONDARIES[weapon]["ammo"]
	if not infinite_ammo and flight.ammo < cost:
		sound.play_cue("systems_denied")
		hud.show_message("INSUFFICIENT ORDNANCE / %s NEEDS %d" % [CampaignState.SECONDARIES[weapon]["name"].to_upper(), cost])
		if flight.ammo == 0:
			_voice_event("ordnance_empty")
		return
	if flight.secondary_cooldown > 0.0:
		return
	var locks: Array[RangeTarget] = []
	if weapon == "swarm":
		locks = _swarm_targets()
	if weapon == "swarm" and locks.is_empty():
		sound.play_cue("systems_denied")
		hud.show_message("NO CLEAR SWARM LOCK / FACE AN ENEMY")
		return
	var projectiles: int = 3 if weapon == "swarm" else 0 if weapon == "emp" else 1
	if torpedoes.size() + projectiles > MAX_PLAYER_ORDNANCE:
		sound.play_cue("systems_denied")
		hud.show_message("SECONDARY CHANNEL BUSY / WAIT FOR ACTIVE ROUNDS")
		return
	if not infinite_ammo:
		flight.ammo -= cost
	var shot_count: int = maxi(1, projectiles)
	flight.shots += shot_count
	campaign.stats["shots"] += shot_count
	flight.secondary_cooldown = FlightState.EMP_COOLDOWN if weapon == "emp" else 0.8
	if weapon == "emp":
		_fire_emp()
	else:
		for i in range(projectiles):
			var torpedo := PlayerTorpedo.new()
			torpedo.position = camera.to_global(Vector3((i - 1) * 0.8 if weapon == "swarm" else 0.0, -0.35, -3.5))
			torpedo.direction = _weapon_direction(torpedo.position)
			if weapon == "swarm":
				torpedo.homing = true
				torpedo.speed = 155.0
				torpedo.homing_target = locks[i % locks.size()]
				torpedo.direction = (torpedo.homing_target.aim_point() - torpedo.position).normalized()
			var damage: int = 3 if weapon == "swarm" else 8
			torpedo.impacted.connect(func(result: Dictionary) -> void:
				_strike(result, damage, true)
				sound.play_cue("torpedo_burst"))
			add_child(torpedo)
			torpedoes.append(torpedo)
		if weapon == "swarm":
			hud.show_message("SWARM AWAY / %d TARGET LOCKS / -2 ORDNANCE" % mini(3, locks.size()))
	sound.play_cue("secondary_" + weapon)
	_voice_event("ordnance_" + weapon)

func _secondary_visible(at: Vector3, radius: float, permitted_body: CollisionObject3D = null) -> bool:
	var distance: float = camera.global_position.distance_to(at)
	var view := _flight_view()
	if distance < camera.near or distance > radius or view.is_position_behind(at):
		return false
	if not get_viewport().get_visible_rect().has_point(view.unproject_position(at)):
		return false
	var query := PhysicsRayQueryParameters3D.create(camera.global_position, at, 1)
	var obstruction: Dictionary = get_world_3d().direct_space_state.intersect_ray(query)
	return obstruction.is_empty() or (permitted_body != null and obstruction["collider"] == permitted_body)

func _swarm_targets() -> Array[RangeTarget]:
	var locks: Array[RangeTarget] = []
	for target in targets:
		if target.destroyed or target.collision_layer == 0 or not target.guided_lockable:
			continue
		if not (target is EnemyFighter or target is GroundTurret or target is PirateSkirmisher or target is BossPart):
			continue
		if target is BossPart and not target.unlocked:
			continue
		if _secondary_visible(target.aim_point(), 450, target if target is GroundTurret else null):
			locks.append(target)
	locks.sort_custom(func(a: RangeTarget, b: RangeTarget) -> bool:
		return camera.global_position.distance_squared_to(a.aim_point()) < camera.global_position.distance_squared_to(b.aim_point()))
	return locks.slice(0, 3)

func _fire_emp() -> void:
	var cleared: int = 0
	var stunned: int = 0
	var freighter: EnemyFighter
	for missile in missiles:
		if missile.active and _secondary_visible(missile.global_position, EMPPulse.RANGE) and missile.receive_hit():
			cleared += 1
			_spawn_burst(missile.global_position, -missile.direction)
			sound.play_destruction(ImpactSpray.surface_for(missile))
	for target in targets:
		if target.destroyed or target.collision_layer == 0 or not _secondary_visible(target.aim_point(), EMPPulse.RANGE, target if target is GroundTurret else null):
			continue
		if target is EnemyFighter or target is PirateSkirmisher:
			target.stun()
			stunned += 1
			if target is EnemyFighter and target.merchant and camera.global_position.distance_to(target.global_position) <= CampaignState.Voyage.FREIGHTER_EMP_RANGE:
				freighter = target
		elif target is GroundTurret:
			target.jam_tracking(FlightState.EMP_STUN_DURATION)
			stunned += 1
		elif target is GateEmitter:
			target.jam()
			stunned += 1
	if boss != null and not boss.defeated() and _secondary_visible(boss.core.aim_point(), EMPPulse.RANGE, boss.body):
		boss.stun()
		stunned += 1
		_clear_thermal_sweeps()
	if cleared > 0 or stunned > 0:
		flight.hits += 1
		campaign.stats["hits"] += 1
		flight.hit_flash = 0.1
	flight.interceptions += cleared
	var pulse := EMPPulse.new()
	pulse.position = camera.to_global(Vector3(0, 0, -24))
	add_child(pulse)
	emp_pulses.append(pulse)
	if freighter != null and campaign.voyage.disable_merchant():
		# Jettison towards the pursuer, clear of the intact ship's stern.
		mission_world.disengage_merchant(freighter, camera.global_basis.y)
		_release_freight(camera.global_position.lerp(freighter.global_position, 0.75))
		_update_space_objective()
		_save_space_progress()
	else:
		hud.show_message("EMP NOVA / %d PROJECTILES CLEARED / %d SYSTEMS STUNNED" % [cleared, stunned])

func _advance_torpedoes(delta: float, colliding: bool = true) -> void:
	_advance_emp_pulses(delta)
	_advance_flare_clouds(delta)
	for i in range(torpedoes.size() - 1, -1, -1):
		torpedoes[i].advance(delta, colliding)
		if not torpedoes[i].active:
			torpedoes[i].queue_free()
			torpedoes.remove_at(i)

func _clear_torpedoes() -> void:
	for torpedo in torpedoes:
		torpedo.queue_free()
	torpedoes.clear()
	for pulse in emp_pulses:
		pulse.queue_free()
	emp_pulses.clear()
	for cloud in flare_clouds:
		cloud.queue_free()
	flare_clouds.clear()

func _advance_emp_pulses(delta: float) -> void:
	for i in range(emp_pulses.size() - 1, -1, -1):
		emp_pulses[i].advance(delta)
		if emp_pulses[i].complete():
			emp_pulses[i].queue_free()
			emp_pulses.remove_at(i)

func deploy_countermeasures() -> void:
	if mode != Mode.FLIGHT or not is_campaign:
		sound.play_cue("systems_denied")
		hud.show_message("COUNTERMEASURES REQUIRE ACTIVE MISSION FLIGHT")
		return
	if not campaign.countermeasures:
		sound.play_cue("systems_denied")
		hud.show_message("NO COUNTERMEASURE POD / FIT ONE AT ASTRA MARKET")
		return
	if campaign.flares <= 0:
		sound.play_cue("systems_denied")
		hud.show_message("FLARE POD EMPTY / RELOAD AT ASTRA MARKET")
		return
	if flight.countermeasure_cooldown > 0:
		sound.play_cue("systems_denied")
		hud.show_message("COUNTERMEASURES RECHARGING / %.1fs" % flight.countermeasure_cooldown)
		_voice_event("flare_cooldown")
		return
	var threats: Array[EnemyMissile] = []
	for missile in missiles:
		var relative: Vector3 = camera.global_position - missile.global_position
		if missile.active and not missile.diverted and relative.length() <= FlareCloud.RANGE and missile.direction.dot(relative.normalized()) > 0:
			threats.append(missile)
	threats.sort_custom(func(a: EnemyMissile, b: EnemyMissile) -> bool:
		return camera.global_position.distance_squared_to(a.global_position) < camera.global_position.distance_squared_to(b.global_position))
	if threats.is_empty():
		sound.play_cue("systems_denied")
		hud.show_message("NO NEARBY MISSILE LOCKS / FLARE CHARGE HELD")
		return
	var diverted: int = 0
	for i in range(mini(FlareCloud.MAX_DIVERTED, threats.size())):
		var escape: Vector3 = camera.global_basis.x * (-1 if i % 2 == 0 else 1) + camera.global_basis.y * 0.35
		if threats[i].divert(camera.global_position, escape):
			diverted += 1
	campaign.flares -= 1
	flight.countermeasure_cooldown = FlightState.COUNTERMEASURE_COOLDOWN
	flight.deflections += diverted
	var cloud := FlareCloud.new()
	add_child(cloud)
	cloud.global_transform = camera.global_transform
	cloud.carrier_velocity = -camera.global_basis.z * flight.speed
	flare_clouds.append(cloud)
	sound.play_cue("flare_deploy")
	hud.show_message("CHAFF / FLARES DEPLOYED / %d MISSILES DIVERTED / %d CHARGES LEFT" % [diverted, campaign.flares])
	if diverted > 0:
		_voice_event("flare_deployed")

func _advance_flare_clouds(delta: float) -> void:
	for i in range(flare_clouds.size() - 1, -1, -1):
		flare_clouds[i].advance(delta)
		if flare_clouds[i].complete():
			flare_clouds[i].queue_free()
			flare_clouds.remove_at(i)

func _add_flash(node: MeshInstance3D, duration: float, spray: ImpactSpray = null) -> void:
	add_child(node)
	beams.append({"node": node, "remaining": duration, "duration": duration, "spray": spray})

func _spawn_burst(at: Vector3, outward := Vector3.ZERO) -> void:
	var burst := Discharge.glow(Color("#ff9b42"), 4.6, 0.12)
	burst.position = at
	var spray := ImpactSpray.new()
	_add_flash(burst, 0.24, spray)
	Discharge.drive(burst, 0.0, 2.6)
	# The ejected particles continue in world space as the flash expands.
	spray.top_level = true
	burst.add_child(spray)
	if outward.is_zero_approx():
		outward = at.direction_to(camera.global_position)
	spray.build(at, outward.normalized(), ImpactSpray.Surface.HULL, 0.87, settings["reduced_effects"], null, true)
	spray.spray_material.set_shader_parameter(&"orbital", _vacuum_effects())

func _update_beams(delta: float) -> void:
	for i in range(beams.size() - 1, -1, -1):
		var item := beams[i]
		item.remaining -= delta
		if item.remaining <= 0.0:
			item.node.queue_free()
			beams.remove_at(i)
			continue
		var age: float = 1.0 - item.remaining / item.duration
		var fade := 1.0 - smoothstep(0.10, 1.0, age)
		if item.spray != null:
			item.spray.advance(delta)
			item.node.scale = Vector3.ONE * (1.0 + 1.4 * age)
			fade *= 2.6 * exp(-age * 4.8)
		Discharge.drive(item.node, age, fade)

func _clear_beams() -> void:
	combat_lights.clear()
	for beam in beams:
		beam["node"].queue_free()
	beams.clear()
	for bolt in plasma_bolts:
		bolt.queue_free()
	plasma_bolts.clear()
	if tachyon_beam != null:
		tachyon_beam.queue_free()
		tachyon_beam = null

func _fire_enemy_laser(fighter: EnemyFighter) -> void:
	if mode != Mode.FLIGHT or campaign.phase != "orbit": return
	sound.play_cue("enemy_laser")
	var direction := -fighter.global_basis.z
	var origin := fighter.global_position + direction * 6
	var end := origin + direction * EnemyFighter.LASER_RANGE
	var query := PhysicsRayQueryParameters3D.create(origin, end, 3, [fighter.get_rid()])
	var obstruction := get_world_3d().direct_space_state.intersect_ray(query)
	if not obstruction.is_empty(): end = obstruction.position
	var closest := Geometry3D.get_closest_point_to_segment(camera.global_position, origin, end)
	if camera.global_position.distance_to(closest) <= flight.collision_radius and flight.roll_remaining <= 0 and flight.evade_remaining <= 0:
		end = closest
		_apply_pilot_damage("INTERCEPTOR LASER", fighter.pursuit.laser_damage if fighter.pursuit != null else 6.0)
	elif (campaign.voyage.encounter == "defense" or line_escort != null) and obstruction.get("collider") is RescueConvoy and not rescue_convoy.destroyed:
		rescue_convoy.apply_damage(8)
		campaign.voyage.defense_damage = rescue_convoy.damage
		_spawn_burst(end, -direction)
		if rescue_convoy.destroyed:
			_spawn_breakup(rescue_convoy, true)
			hud.show_message("JO LOST / RESTARTING SCREEN" if line_escort != null else "CONTRACT FAILED / DESTROY REMAINING RAIDERS")
			_save_space_progress()
		else:
			hud.show_message("TENDER UNDER FIRE / DESTROY THE BOMBER")
	var muzzle := fighter.laser_port()
	var beam := Discharge.channel(Color("#ff4536"), 0.58, Discharge.Shape.TRACER)
	Discharge.align(beam, muzzle, end)
	_add_flash(beam, 0.14)
	var glint := Discharge.glow(Color("#ff4a2b"), 1.55, 0.18)
	glint.position = muzzle + direction * 0.04
	_add_flash(glint, 0.14)

func _boss_special_hit(attack_name: String, damage: float) -> void:
	if mode != Mode.FLIGHT or flight.evade_remaining > 0 or flight.roll_remaining > 0:
		return
	if not _apply_pilot_damage(attack_name, damage):
		return
	match boss.sector:
		"cryo":
			_apply_frost()
		"ignis":
			if flight.add_external_heat(damage):
				hud.show_message("EXTERNAL HEAT OVERLOAD / VENTING")
				sound.play_cue("vent_overheat")
		"xylo":
			if flight.apply_spores():
				hud.show_message("SPORE HIT / RADAR INTERFERENCE")
				sound.play_cue("spore_static")

func _launch_missile(origin: Vector3, direction: Vector3, source_boss: BossEncounter = null) -> void:
	if mode != Mode.FLIGHT or missiles.size() >= MAX_MISSILES:
		return
	var missile := EnemyMissile.new()
	if source_boss != null:
		missile.boss_fire_control = weakref(source_boss)
	elif mission_world != null and mission_world.pursuit != null:
		missile.damage = mission_world.pursuit.missile_damage
	missile.frost = is_campaign and campaign.sector == "cryo" and flight.missiles_launched % 3 == 1
	missile.biological = is_campaign and campaign.sector == "xylo"
	missile.position = origin
	missile.direction = direction
	missile.hit_pilot.connect(_missile_impact.bind(missile))
	add_child(missile)
	missiles.append(missile)
	flight.missiles_launched += 1
	if camera.global_position.distance_squared_to(origin) < 180.0 * 180.0:
		sound.play_cue("enemy_bioshot" if missile.biological else "enemy_missile")
	_spawn_burst(origin, direction)

func _missile_impact(missile: EnemyMissile = null) -> void:
	var damage := missile.damage if missile != null else EnemyMissile.DAMAGE
	if flight.deflect_projectile():
		if is_instance_valid(missile):
			_spawn_burst(missile.global_position, -missile.direction)
		sound.play_cue("missile_deflect")
		hud.show_message("INCOMING MISSILE DEFLECTED")
	elif _apply_pilot_damage("MISSILE IMPACT", 18.0 if flight.training else damage):
		flight.missile_hits += 1
		if is_instance_valid(missile) and missile.frost:
			_apply_frost()

func _advance_missiles(delta: float, previous_pilot: Vector3, pilot: Vector3, dangerous: bool = true) -> void:
	for i in range(missiles.size() - 1, -1, -1):
		missiles[i].advance(delta, previous_pilot, pilot, flight.collision_radius, dangerous)
		if not missiles[i].active:
			missiles[i].queue_free()
			missiles.remove_at(i)

func _clear_missiles() -> void:
	for missile in missiles:
		missile.queue_free()
	missiles.clear()
	hud.incoming.clear()

func _update_transfer_guide() -> void:
	hud.guide_radius = 0
	if not is_campaign:
		return
	if line_escort != null:
		line_escort.project(hud, _flight_view())
	elif campaign.phase == "ground" and ground_branch != null and is_instance_valid(ground_branch.rescue):
		var rescue := ground_branch.rescue
		if rescue.wing_light != null:
			hud.track_transfer(_flight_view(), rescue.wing_light.global_position, rescue.WING_RADIUS, rescue.formation / rescue.HOLD_SECONDS, rescue.in_formation)
		elif campaign.sector == "xylo" and rescue.cargo != null:
			hud.track_transfer(_flight_view(), rescue.cargo.global_position, rescue.REED_RADIUS)
	elif campaign.phase == "asteroids" and is_instance_valid(rescue_convoy):
		var light := rescue_convoy.wing_light
		if light != null and light.visible:
			var progress := rescue_convoy.formation_time / RescueConvoy.ESCORT_DURATION
			hud.track_transfer(_flight_view(), light.global_position, RescueConvoy.ESCORT_RADIUS, progress, progress > 0)

func _track_escort(view: Camera3D) -> void:
	hud.friendly_aim = false
	if not is_instance_valid(rescue_convoy) or rescue_convoy.destroyed:
		return
	# The muzzle, the cockpit camera and the chase view do not coincide.
	# Test the same sight ray as the primary so a hostile in front of a
	# protected vessel can still be engaged safely.
	if flight.primary_level == 2:
		# A tachyon beam can pass through light fighters on the same ray.
		_trace_tachyon(false, true)
	else:
		var start := camera.project_ray_origin(cursor)
		var ray := PhysicsRayQueryParameters3D.create(start, start + _weapon_direction(start) * 490, 7)
		ray.collide_with_areas = true
		hud.friendly_aim = get_world_3d().direct_space_state.intersect_ray(ray).get("collider") == rescue_convoy
	if not view.is_position_behind(rescue_convoy.global_position):
		hud.contacts.append({"screen": view.unproject_position(rescue_convoy.global_position),
			"escort_hull": 1.0 - float(rescue_convoy.damage) / rescue_convoy.max_damage,
			"tow": rescue_convoy.tow_screen_bounds(view) if rescue_convoy.section != null else Rect2(),
			"urgent": true})

func _update_contacts() -> void:
	var view := _flight_view()
	_update_transfer_guide()
	var previous_tractor: bool = hud.tractor_active
	var previous_hazard_alert := _has_hazard_warning()
	var previous_vent_warning: bool = hud.vent_warning
	var previous_gate_warning: bool = hud.gate_warning
	var stealth_seen: bool = false
	var closest_module: Dictionary = {}
	var focused_part: BossPart
	var focus_radius_squared := 38.0 * 38.0
	hud.contacts.clear()
	hud.incoming.clear()
	_track_escort(view)
	var previous_collision := hud.sensors.collision_seconds
	hud.sensors.belt = mission_world if is_campaign and campaign.phase == "asteroids" else null
	hud.hoop_labels.clear()
	for hoops in [credit_hoops, mission_world.belt_hoops if hud.sensors.belt != null else null]:
		if hoops != null and hoops.hoop != null and hoops.symbol.visible and not view.is_position_behind(hoops.symbol.global_position):
			hud.hoop_labels.append(view.unproject_position(hoops.symbol.global_position))
	hud.scan_flight_deck(camera, targets, missiles, mineral_pickups, ground_branch.supplies if ground_branch != null else [], director.tracked if is_instance_valid(director.tracked) else null, view)
	if is_inf(previous_collision) and is_finite(hud.sensors.collision_seconds):
		sound.play_cue("hazard_alert")
	hud.salvage_contacts.clear()
	hud.blast_warning = false
	hud.tractor_active = false
	hud.web_warning = false
	hud.radar_jam = 0.0
	hud.thermal_warning = not thermal_sweeps.is_empty()
	hud.vent_warning = false
	hud.frost_warning = false
	hud.gate_warning = false
	hud.lightning_warning = false
	hud.acid_warning = false
	if surface_events.warning() and not view.is_position_behind(surface_events.effect.global_position):
		var point: Vector3 = surface_events.effect.global_position
		hud.contacts.append({"screen": view.unproject_position(point), "distance": camera.global_position.distance_to(point), "color": VectorArt.AMBER, "label": surface_events.warning_text(), "urgent": true})
	for field in xylo_fields:
		if field.kind == XyloField.Kind.ACID and (field.warning() or field.active(field.age)) and camera.global_position.distance_to(field.global_position) < 120 and not view.is_position_behind(field.global_position):
			hud.acid_warning = true
	for gate in laser_gates:
		if (not gate.emitters[0].destroyed or not gate.emitters[1].destroyed) and camera.global_position.distance_to(gate.global_position) < 160 and not view.is_position_behind(gate.global_position):
			hud.gate_warning = true
	for vent in heat_vents:
		if (vent.warning() or vent.erupting(vent.age)) and camera.global_position.distance_to(vent.global_position) < 120 and not view.is_position_behind(vent.global_position):
			hud.vent_warning = true
	for frost in frost_fields:
		if (frost.warning() or frost.active(frost.age)) and camera.global_position.distance_to(frost.global_position) < 120 and not view.is_position_behind(frost.global_position):
			hud.frost_warning = true
	for lightning in lightning_fields:
		var strike_point := lightning.to_global(lightning.landing)
		if (lightning.warning() or lightning.active(lightning.age)) and camera.global_position.distance_to(strike_point) < 240 and not view.is_position_behind(strike_point):
			hud.lightning_warning = true
			hud.contacts.append({"screen": view.unproject_position(strike_point + Vector3.UP * 3), "distance": camera.global_position.distance_to(strike_point), "color": VectorArt.AMBER, "label": "LIGHTNING / CLEAR STRIKE POINT", "urgent": true})
	for turret in turrets:
		if not turret.destroyed:
			hud.radar_jam = maxf(hud.radar_jam, turret.tracking_jammed)
	if mission_world != null:
		for web in mission_world.webs:
			if not web.disabled and camera.global_position.distance_to(web.global_position) < 120.0 and not view.is_position_behind(web.global_position):
				hud.web_warning = true
	for target in targets:
		if target.destroyed or not target.is_visible_in_tree():
			continue
		var anchor := target.aim_point()
		var distance := camera.global_position.distance_to(anchor)
		if target is Asteroid and (target.indestructible or distance > 140.0):
			continue
		if target is EggShip and distance > (200.0 if target.protected_brood else 140.0):
			continue
		if distance < 8.0 or distance > 450.0 or view.is_position_behind(anchor):
			continue
		if (target is FallingIce or target is EnemyFighter or target is PirateSkirmisher) and target.expired:
			continue
		var tint: Color = VectorArt.HOSTILE if target is GroundTurret else VectorArt.AMBER if target is BossPart and not target.core else VectorArt.CYAN
		if target is BossTurret:
			tint = VectorArt.HOSTILE
		elif target is BossPart and target.core and target.biological:
			tint = Color("#ff8280")
		elif target is ThermalEmitter:
			tint = Color("#ffb650")
		elif target is DroneBay:
			tint = VectorArt.HOSTILE
		elif target is BossRadar:
			tint = Color("#58f5bb")
		if target is WebNode:
			tint = VectorArt.AMBER
		elif target is RadarDish:
			tint = Color("#58f5bb")
		elif target is PirateSkirmisher:
			tint = VectorArt.HOSTILE
		if target is Asteroid or target is EggShip:
			tint = target.tint()
		if target is EnemyFighter and target.shield_blocks(camera.global_position):
			tint = Color("#52bcff")
		if not target.guided_lockable and target is EnemyFighter:
			tint = VesperaArt.SIGNAL.darkened(0.25)
			stealth_seen = stealth_seen or distance < 160
		var label: String = "SHIMMER" if not target.guided_lockable and target is EnemyFighter and distance < 160 else ("EMITTER" if distance < 160 else "") if target is GateEmitter else "RADAR / JAM TRACKING" if target is RadarDish else "WEB NODE" if target is WebNode else ""
		if target is EnemyFighter and target.guided_lockable and mission_world != null:
			label = mission_world.contact_label(target)
			if target.assault_target != null:
				tint = VectorArt.HOSTILE
			elif target.merchant:
				tint = VectorArt.AMBER
				if distance <= CampaignState.Voyage.FREIGHTER_EMP_RANGE and campaign.selected_secondary == "emp" and flight.secondary_cooldown <= 0.0 and _has_emp_charge():
					label += " / EMP IN RANGE"
		if target is BurrowEye:
			tint = Color("#ff5953")
			label = "EYE" if distance < 110.0 else ""
		elif target is PirateSkirmisher:
			label = ("GUARDIAN" if target.biological else "PIRATE") + (" / RETURNING FIRE" if target.engaged else " / OPTIONAL")
		elif target is FallingIce:
			tint = VectorArt.AMBER
			label = ("RUIN" if target is RuinFall else "ICE") + (" / SHOOT OR KEEP CENTER" if target.warning() else " / FALLING / EVADE" if target.started else " / SHOOT TO CLEAR")
		elif target is EggShip:
			label = "BROOD / HOLD FIRE" if target.infested else "NUTRIENT CARGO" if target.cargo else ""
			if flight.elapsed > 12:
				_voice_event("xylo_egg")
		var contact := {"screen": view.unproject_position(anchor), "distance": distance, "color": tint, "label": label}
		if target is EnemyFighter and (target.assault_target != null or (target.encounter_id == 0 and mission_world != null and mission_world.encounter in ["assassin", "fugitive", "trader", "patrol"])):
			contact["urgent"] = true
			contact["priority_target"] = true
		if target is EggShip and target.infested:
			contact["label_screen"] = target.warning_anchor(view)
		if target is FallingIce or (target is EggShip and target.infested):
			contact["urgent"] = true
		if target is BossPart:
			contact["boss_part"] = true
			contact["shielded"] = not target.unlocked
			if target.unlocked and target.impact_remaining > 0.0:
				contact["impact_armor"] = float(target.armor) / target.maximum_armor
				contact["impact_alpha"] = minf(1.0, target.impact_remaining / 0.15)
			var offset_sq := cursor.distance_squared_to(contact.screen)
			if boss != null and offset_sq < focus_radius_squared:
				closest_module = contact
				focused_part = target
				focus_radius_squared = offset_sq
		hud.contacts.append(contact)
	if focused_part != null:
		closest_module["focused_module"] = boss.target_hint(focused_part)
	if hud.vent_warning and not previous_vent_warning:
		_voice_event("ignis_vent")
	if hud.gate_warning and not previous_gate_warning:
		_voice_event("laser_gate")
	if stealth_seen and not voice_stealth_seen:
		_voice_event("stealth_fighter")
	voice_stealth_seen = stealth_seen
	if ground_branch != null and is_campaign and campaign.phase == "ground":
		for supply in ground_branch.supplies:
			var distance: float = camera.global_position.distance_to(supply.global_position)
			if supply.active and supply.is_visible_in_tree() and distance < 250 and not view.is_position_behind(supply.global_position):
				hud.contacts.append({"screen": view.unproject_position(supply.global_position), "distance": distance, "color": supply.color(), "label": supply.label(campaign, flight), "urgent": true})
	var nearest_cargo: MineralPickup
	var nearest_range := INF
	for pickup in mineral_pickups:
		hud.tractor_active = hud.tractor_active or pickup.being_pulled
		var distance := camera.global_position.distance_to(pickup.global_position)
		if pickup.needs_scoops() and distance < nearest_range:
			nearest_cargo = pickup
			nearest_range = distance
		if pickup.active and not view.is_position_behind(pickup.global_position) and distance < 200:
			var screen := view.unproject_position(pickup.global_position)
			if pickup.needs_scoops():
				var cargo_name: String = CampaignState.Voyage.GOODS[pickup.good][0]
				hud.contacts.append({"screen": screen, "distance": distance, "color": VectorArt.AMBER if pickup.good == "capsule" else VectorArt.CYAN, "label": cargo_name.to_upper(), "urgent": true})
			else:
				hud.salvage_contacts.append(screen)
	if nearest_cargo != null and campaign.voyage.scoops:
		hud.track_bearing(view, nearest_cargo.global_position, true)
	if hud.tractor_active and not previous_tractor:
		sound.play_cue("tractor_lock")
	for blast in volatile_blasts:
		if not blast.fired and camera.global_position.distance_to(blast.global_position) < VolatileBlast.PILOT_RADIUS + 35.0:
			hud.blast_warning = true
	if _has_hazard_warning() and not previous_hazard_alert:
		sound.play_cue("hazard_alert")
	for missile in missiles:
		if missile.active and not missile.diverted:
			if view.is_position_behind(missile.position):
				var local: Vector3 = view.to_local(missile.position)
				var viewport: Vector2 = get_viewport().get_visible_rect().size
				# Keep the projection outside the glass so the warning draws
				# as a bearing pointer, never an aimable missile diamond.
				hud.incoming.append(Vector2(viewport.x * (1.05 if local.x >= 0 else -0.05), viewport.y * 0.7))
			else:
				hud.incoming.append(view.unproject_position(missile.position))

func _has_hazard_warning() -> bool:
	return hud.frost_warning or hud.vent_warning or hud.gate_warning or hud.lightning_warning or hud.acid_warning or hud.web_warning or hud.blast_warning

func _refresh_cabin_hazards(delta: float) -> void:
	var active_cockpit := is_campaign and ship_loss == null and mode in [Mode.FLIGHT, Mode.PAUSE, Mode.DEBUG, Mode.NAMED_GAMES, Mode.TRANSITION]
	var paused := mode in [Mode.PAUSE, Mode.DEBUG, Mode.NAMED_GAMES, Mode.SAVE_ERROR]
	var ship_id := campaign.ship if campaign != null and not campaign.ship.is_empty() else cockpit_skin
	cabin_hazards.update_state(delta, flight, ship_id, active_cockpit, paused, bool(settings["reduced_effects"]))

func _process(delta: float) -> void:
	if mode == Mode.INSTALL:
		installation.advance(delta)
		return
	if terrain_warmup < VectorArt.TERRAIN_CACHE_CHUNKS and mode in [Mode.TITLE, Mode.MARKET]:
		_warm_terrain_strip()
	_refresh_cabin_hazards(delta)
	if interference.running:
		if mode in [Mode.FLIGHT, Mode.PAUSE, Mode.DEBUG, Mode.NAMED_GAMES]:
			interference.advance(delta, mode != Mode.FLIGHT)
		else:
			interference.cancel()
	music.interruption_gain = interference.score_gain
	if mode == Mode.CAMPAIGN_COMPLETE and homecoming_clock >= 0:
		_advance_homecoming(delta)
	weapon_lamp.light_energy *= exp(-delta * (5.0 if settings["reduced_effects"] else 11.0))
	var now: int = Time.get_ticks_usec()
	var frame_ms: float = float(now - last_frame_usec) / 1000.0 if last_frame_usec > 0 else 0.0
	last_frame_usec = now
	if hud == null:
		return
	if mode == Mode.FLIGHT or (mode == Mode.TRANSITION and not sequence.is_empty()):
		sound.update_engine("engine_surface" if surface_flight else "engine_space", flight.speed)
	elif mode not in [Mode.PAUSE, Mode.DEBUG, Mode.NAMED_GAMES, Mode.COMPLETE]:
		sound.update_engine("", 0)
	if music != null and automation != "--music-test":
		var audio_mode := named_games_origin if mode == Mode.NAMED_GAMES else mode
		var scene: String = "title"
		if ship_loss != null:
			scene = AmbientMusic.SHIP_LOSS
		elif audio_mode == Mode.SHIFT:
			scene = AmbientMusic.CANTINA if _shift_kind in ["tables", "dishes"] and Atlas.has_pub(campaign.voyage.system_id) else "station"
		elif audio_mode == Mode.JUMP and campaign.voyage.run == "jail":
			scene = "station"
		elif audio_mode == Mode.MARKET:
			scene = "station"
			if is_instance_valid(hud.port_console) and hud.port_console.is_visible_in_tree() and hud.port_console.in_cantina():
				scene = AmbientMusic.CANTINA
				hud.port_console.now_playing(music.band.title if music.enabled() else "")
		elif is_campaign and campaign != null and audio_mode not in [Mode.TITLE, Mode.CAMPAIGN_COMPLETE]:
			scene = campaign.sector
			if boss != null and not boss.defeated():
				scene = AmbientMusic.ENRAGED if boss.rage_stage == 2 else AmbientMusic.BOSS_BATTLE
		elif audio_mode in [Mode.FLIGHT, Mode.PAUSE, Mode.COMPLETE] and flight.training:
			scene = "ignis"
		music.request_scene(scene)
		var held: bool = audio_mode == Mode.SHIFT and modal != null and modal.get_child(0).sound.paused
		if scene == AmbientMusic.CANTINA and audio_mode == Mode.MARKET:
			held = hud.port_console.sound.paused
		music.set_paused(held or audio_mode in [Mode.PAUSE, Mode.DEBUG, Mode.SAVE_ERROR] or (audio_mode == Mode.TRANSITION and sequence.is_empty() and ship_loss == null))
		if automation_music and music.enabled():
			automation_music_peak = maxf(automation_music_peak, AudioServer.get_bus_peak_volume_left_db(AudioServer.get_bus_index(music.bus_name), 0))
	hud.fps = float(Engine.get_frames_per_second())
	if ship_loss != null:
		ship_loss.advance(delta)
		if ship_loss.age >= PlayerDestruction.DURATION:
			_end_ship_loss()
			_show_market()
	if (mode in [Mode.TITLE, Mode.MARKET] or (mode == Mode.NAMED_GAMES and named_games_origin == Mode.MARKET)) and station is StationHangar:
		station.advance(delta)
		if astra_overview != null:
			astra_overview.advance(station.age, hangar_cam_preset == 0)
		if mode != Mode.TITLE:
			_advance_docked_repairs(delta)
		if _hangar_controls_active():
			var pan_x: float = Input.get_axis("strafe_left", "strafe_right") + Input.get_axis("ui_left", "ui_right")
			var pan_y: float = Input.get_axis("strafe_down", "strafe_up") + Input.get_axis("ui_down", "ui_up")
			if absf(pan_x) > 0.01 or absf(pan_y) > 0.01:
				hangar_look_offset.x = clampf(hangar_look_offset.x - clampf(pan_x, -1.0, 1.0) * delta * 0.95, -1.35, 1.35)
				hangar_look_offset.y = clampf(hangar_look_offset.y + clampf(pan_y, -1.0, 1.0) * delta * 0.75, -0.75, 0.75)
			_apply_hangar_camera()
	if is_campaign and campaign != null:
		hud.campaign = campaign
	if boss != null and mode == Mode.FLIGHT:
		hud.objective = boss.objective()
		hud.boss_fraction = boss.health_fraction()
		if boss.rage_stage > 0 and not (is_campaign and campaign.escort_lost()):
			var title: String = SectorCatalog.ORBITAL_BOSSES[boss.sector] if boss.orbital else SectorCatalog.GROUND_BOSSES[boss.sector]
			hud.phase_title = title.to_upper() + (" / ENRAGED" if boss.rage_stage == 2 else " / RETALIATING")
		hud.boss_warning = boss.attack_warning()
	else:
		hud.boss_warning = ""
	var measuring_transit: bool = mode == Mode.TRANSITION and ((automation == "--launch-benchmark" and launch_approach != null) or (automation == "--orbit-benchmark" and sequence == "blockade_exit") or (automation == "--belt-benchmark" and mission_world != null and mission_world.phase == "asteroids") or (automation in ["--boss-benchmark", "--entry-benchmark"] and sequence in ["orbital_victory", "belt_transfer"]))
	var warmed: bool = flight.elapsed > 2.0 or (automation == "--launch-benchmark" and launch_approach != null and launch_approach.age > 2.0)
	if not automation.is_empty() and (mode == Mode.FLIGHT or measuring_transit) and warmed and frame_ms > 0.0:
		telemetry.append(frame_ms)
		minimum_render_size = minimum_render_size.min(get_viewport().get_texture().get_size())
		if profile_frames and frame_ms > 16.67:
			slow_frames.append({"wall": frame_ms, "physics": physics_cost_ms, "fire": fire_cost_ms, "debris": debris_cost_ms,
				"phase": campaign.phase if campaign != null else "training", "sequence": sequence, "elapsed": flight.elapsed,
				"cpu_render": RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid()),
				"gpu_render": RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()),
				"ui_gpu": RenderingServer.viewport_get_measured_render_time_gpu(hud.instrument_viewport.get_viewport_rid()),
				"draws": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), "pieces": debris.size()})
	if not automation.is_empty():
		_run_automation(delta)

func _load_settings() -> void:
	var config := ConfigFile.new()
	var has_quality_key := false
	if not automated_session and automation.is_empty() and not settings_path.is_empty() and FileAccess.file_exists(settings_path):
		var error: Error = config.load(settings_path)
		if error != OK:
			push_error("Cannot read settings: " + error_string(error))
			hud.show_message("SETTINGS COULD NOT BE READ. DEFAULTS ARE ACTIVE.")
		else:
			has_quality_key = config.has_section_key("flight_lab", "graphics_quality")
			for key: String in settings:
				var value: Variant = config.get_value("flight_lab", key, settings[key])
				if typeof(value) != typeof(settings[key]) or (key in ["response", "graphics_quality"] and (value < 0 or value > 2)) or (key in ["voice_volume", "music_volume", "crowd_volume"] and (value < 0 or value > 100)):
					push_warning("Invalid setting ignored: " + key)
					hud.show_message("INVALID SETTING: " + key.to_upper())
				else:
					settings[key] = value
	if PilotBindings.validated(settings.pilot_keys).is_empty():
		settings.pilot_keys = {}
		hud.show_message("INVALID KEY ASSIGNMENTS / DEFAULTS RESTORED")
	PilotBindings.install(settings.pilot_keys)
	if has_quality_key:
		settings["reduced_effects"] = int(settings["graphics_quality"]) == 0
	else:
		settings["graphics_quality"] = 0 if bool(settings["reduced_effects"]) else 1
	_applied_graphics_quality = int(settings["graphics_quality"])
	_applied_reduced_effects = bool(settings["reduced_effects"])
	_apply_settings()

func _step_graphics_quality(delta_step: int, wrap: bool) -> void:
	var current := int(settings.get("graphics_quality", 1))
	var next := posmod(current + delta_step, 3) if wrap else clampi(current + delta_step, 0, 2)
	if next == current and not wrap:
		SynthAudio.play_ui(get_tree(), "ui_denied")
		hud.show_graphics_level(GRAPHICS_NAMES[current])
		return
	_change_setting("graphics_quality", next)
	SynthAudio.play_ui(get_tree(), "ui_adjust")
	hud.show_graphics_level(GRAPHICS_NAMES[next])
	var selector := hud.menu.find_child("GraphicsQualitySelector", true, false) as OptionButton
	if selector:
		selector.select(next)

func _change_setting(key: String, value: Variant) -> void:
	settings[key] = value
	if key == "pilot_keys":
		PilotBindings.install(value)
	elif key == "graphics_quality":
		var q := clampi(int(value), 0, 2)
		settings["graphics_quality"] = q
		settings["reduced_effects"] = (q == 0)
		_applied_graphics_quality = q
		_applied_reduced_effects = (q == 0)
	elif key == "reduced_effects":
		var r := bool(value)
		settings["reduced_effects"] = r
		settings["graphics_quality"] = 0 if r else 1
		_applied_reduced_effects = r
		_applied_graphics_quality = int(settings["graphics_quality"])
	_apply_settings()
	if automated_session or not automation.is_empty() or settings_path.is_empty():
		return
	var config := ConfigFile.new()
	for name: String in settings:
		config.set_value("flight_lab", name, settings[name])
	var error: Error = config.save(settings_path)
	if error != OK:
		push_error("Cannot save settings: " + error_string(error))
		hud.show_message("SETTINGS COULD NOT BE SAVED.")

func _apply_settings() -> void:
	var raw_q: int = clampi(int(settings.get("graphics_quality", 1)), 0, 2)
	var raw_r: bool = bool(settings.get("reduced_effects", false))
	if raw_q != _applied_graphics_quality:
		raw_r = (raw_q == 0)
		settings["reduced_effects"] = raw_r
	elif raw_r != _applied_reduced_effects:
		raw_q = 0 if raw_r else 1
		settings["graphics_quality"] = raw_q
	_applied_graphics_quality = raw_q
	_applied_reduced_effects = raw_r
	var quality: int = raw_q
	var quality_changed: bool = VectorArt.graphics_quality != quality

	hud.show_target_ranges = settings["target_ranges"]
	hud.show_target_text = not settings["hide_mission_target_text" if is_campaign else "hide_training_target_text"]
	camera.set_cull_mask_value(preload("res://scripts/flight_tags.gd").TEXT_LAYER, hud.show_target_text)
	_sync_flight_view()
	flight.response = FlightState.RESPONSE_RATES[int(settings["response"])]
	if is_campaign and campaign != null and not campaign.ship.is_empty():
		flight.response *= float(CampaignState.SHIPS[campaign.ship]["response"])

	var vp := get_viewport()
	if vp != null:
		VectorArt.configure_viewport(vp, quality)

	VectorArt.set_graphics_quality(quality)
	if quality_changed and not ground_chunks.is_empty() and world != null and launch_approach == null:
		var first_start: float = float(ground_chunks[0].get_meta("start"))
		for chunk in ground_chunks:
			chunk.queue_free()
		ground_chunks.clear()
		next_ground_chunk = first_start
		_stream_ground(flight.distance)
	combat_lights.set_quality(quality)
	high_sun_light.visible = quality >= 2
	high_rim_light.visible = quality >= 2
	weapon_lamp.spot_range = 215.0 if quality >= 2 else 155.0
	headlamp.spot_range = 220.0 if quality >= 2 else 155.0
	headlamp.light_energy = 2.55 if quality >= 2 else 2.1

	for hatchling in parasites:
		hatchling.reduced_motion = combat_lights.reduced
	if combat_lights.reduced:
		interference.cancel()
	if cabin_hazards != null:
		_refresh_cabin_hazards(0.0)
	RenderingServer.global_shader_parameter_set("ground_motion", 0.0 if combat_lights.reduced else 1.0)
	if ocean_material != null:
		_configure_ocean_material()
	var env := get_world_3d().environment
	if env != null:
		env.glow_enabled = quality > 0
		if quality >= 2:
			env.glow_intensity = 1.26
			env.glow_bloom = 0.13
			env.glow_hdr_threshold = 0.90
		elif quality == 1:
			env.glow_intensity = 0.85
			env.glow_bloom = 0.0
			env.glow_hdr_threshold = 1.05
	surface_weather.configure(campaign.sector if is_campaign and campaign != null else "ignis", surface_flight, combat_lights.reduced)
	PrimaryArt.set_reduced_effects(combat_lights.reduced)
	StationHangar.graphics_quality = quality
	StationHangar.reduced_effects = combat_lights.reduced
	if station is StationHangar:
		station.apply_graphics_quality(quality)
	if mission_world != null and mission_world.local_port != null:
		mission_world.local_port.apply_graphics_quality(quality)
	if mission_world != null and mission_world.backdrop != null:
		mission_world.backdrop.apply_quality(quality)
	if approaching_belt != null and approaching_belt.backdrop != null:
		approaching_belt.backdrop.apply_quality(quality)
	if launch_approach == null:
		for target in targets:
			if target is EnemyFighter and not target.destroyed:
				if target.cloak != null:
					target.cloak.refresh()
				if target.has_directional_shield():
					target.refresh_shield_visual()
			elif target is Asteroid and not target.destroyed:
				target.refresh_quality()
		if boss != null and boss.death_time < 0 and boss.cloak != null:
			boss.cloak.refresh()
	AudioServer.set_bus_mute(0, bool(settings["mute"]) or not automation.is_empty())
	var suppress_voice := bool(settings["mute"]) or automated_session or not automation.is_empty()
	if computer_voice != null:
		computer_voice.set_level(int(settings["voice_volume"]), suppress_voice)
	cantina_levels_changed.emit(int(settings.voice_volume), suppress_voice, int(settings.crowd_volume))
	if music != null:
		if automation_music and not automation.is_empty():
			music.set_level(AmbientMusic.DEFAULT_VOLUME, false)
		else:
			music.set_level(int(settings["music_volume"]), bool(settings["mute"]) or automated_session or not automation.is_empty())

func _clear_stage(preserve_boss_radio := false) -> void:
	_end_passage()
	if hangar_observation:
		hangar_observation = false
		hangar_zoom_fov = 75.0
		camera.fov = 75.0
		$CockpitArtworkLayer.show()
	interference.cancel()
	if cabin_hazards != null:
		cabin_hazards.reset()
	hud.guide_radius = 0
	rescue_convoy = null # Parented to world; world owns its lifetime.
	line_escort = null
	hud.friendly_aim = false
	hud.story_seconds = 0
	hud.story_speaker = ""
	hud.story_caption = ""
	victory_reply = ""
	if not preserve_boss_radio:
		computer_voice.end_boss_radio()
	computer_voice.cancel_group("vespera_boarding")
	surface_events.reset()
	_set_canopy_shade(0.0)
	credit_hoops.clear()
	weapon_lamp.light_energy = 0
	_end_ship_loss()
	surface_flight = false
	surface_weather.hide()
	_clear_parasites()
	if launch_approach != null:
		launch_approach.queue_free()
		launch_approach = null
	launch_prepared = false
	camera.far = VectorArt.VIEW_DISTANCE
	if approaching_belt != null:
		approaching_belt.queue_free()
		approaching_belt = null
	if approaching_boss != null:
		approaching_boss.queue_free()
		approaching_boss = null
	if retired_world != null:
		retired_world.queue_free()
		retired_world = null
	_clear_beams()
	_clear_missiles()
	_clear_debris()
	_clear_torpedoes()
	_clear_salvage()
	for sweep in thermal_sweeps:
		sweep.queue_free()
	thermal_sweeps.clear()
	heat_vents.clear()
	frost_fields.clear()
	if not lightning_fields.is_empty():
		get_world_3d().environment.sky.sky_material.set_shader_parameter("storm_glow", 0.0)
	lightning_fields.clear()
	ocean_material = null
	falling_ice.clear()
	laser_gates.clear()
	city_traffic = null
	xylo_fields.clear()
	xylo_rovers = null
	burrow_serpent = null
	voice_stealth_seen = false
	voice_nyx_cloaked = false
	targets.clear()
	turrets.clear()
	towers.clear()
	ground_chunks.clear()
	ground_horizon = null
	ground_branch = null
	director.ground_route = null
	for effect in explosions:
		effect.queue_free()
	explosions.clear()
	mission_world = null
	boss = null
	station = null
	hud.contacts.clear()
	hud.radar_contacts.clear()
	hud.web_warning = false
	hud.radar_jam = 0.0
	hud.thermal_warning = false
	hud.vent_warning = false
	hud.frost_warning = false
	hud.gate_warning = false
	hud.lightning_warning = false
	hud.acid_warning = false
	if world != null:
		remove_child(world)
		world.queue_free()
		world = null

func _spawn_road_turret(sector: String, health_scale: float) -> void:
	var i := next_road_turret
	var turret := GroundTurret.new()
	turret.sector = sector
	turret.health_scale = health_scale
	turret.travel = ROAD_TURRET_START + i * ROAD_TURRET_SPACING
	# Leave the Tempest's two pontoons room to pass the moored boats.
	var verge := 31.0 if sector == "thalassa" and turret.travel >= FlightState.GROUND_DISTANCE else 18.0
	turret.lane.x = -verge if i % 2 == 0 else verge
	turret.phase = float(i % 3) * 0.45
	turret.missile_requested.connect(_launch_missile)
	world.add_child(turret)
	turret.seat_mount(ground_branch != null)
	turrets.append(turret)
	targets.append(turret)
	next_road_turret += 1

func _stream_road_turrets(distance: float) -> void:
	# The boss pursuit has no time limit. Retire passed batteries without recycling
	# a disabled turret ahead of the pilot or restarting the approach's spacing.
	if campaign.phase == "ground_boss":
		next_road_turret = maxi(next_road_turret, ceili((distance - ROAD_TURRET_SPACING - ROAD_TURRET_START) / ROAD_TURRET_SPACING))
		for i in range(turrets.size() - 1, -1, -1):
			var turret := turrets[i]
			if turret.travel < distance - ROAD_TURRET_SPACING:
				turrets.remove_at(i)
				targets.erase(turret)
				turret.collision_layer = 0
				turret.queue_free()
	while ROAD_TURRET_START + next_road_turret * ROAD_TURRET_SPACING <= distance + VectorArt.VIEW_DISTANCE:
		_spawn_road_turret(campaign.sector, campaign.health_multiplier())

func _stream_ground(distance: float) -> void:
	while not ground_chunks.is_empty() and float(ground_chunks[0].get_meta("start")) < distance - VectorArt.CHUNK_LENGTH * 3:
		ground_chunks[0].queue_free()
		ground_chunks.pop_front()
	while next_ground_chunk < distance + VectorArt.VIEW_DISTANCE + VectorArt.CHUNK_LENGTH:
		var chunk: Node3D
		if is_campaign and campaign != null and FrontierArt.is_frontier(campaign.sector):
			chunk = FrontierArt.terrain_chunk(next_ground_chunk, campaign.sector, ground_branch != null)
		elif is_campaign and campaign != null and campaign.sector == "xylo":
			chunk = XyloArt.terrain_chunk(next_ground_chunk, ground_branch != null)
		elif is_campaign and campaign != null and campaign.sector == "vespera":
			chunk = VesperaArt.terrain_chunk(next_ground_chunk, ground_branch != null)
		else:
			chunk = VectorArt.terrain_chunk(next_ground_chunk, ground_branch != null, is_campaign and campaign != null and campaign.sector == "cryo")
		chunk.set_meta("start", next_ground_chunk)
		_add_ground_cover(chunk)
		world.add_child(chunk)
		_bind_ocean(chunk)
		ground_chunks.append(chunk)
		next_ground_chunk += VectorArt.CHUNK_LENGTH

func _add_ground_cover(chunk: Node3D) -> void:
	var body := StaticBody3D.new()
	body.collision_layer = 1 if is_campaign else FleetArt.PILOT_LAYER
	body.collision_mask = 0
	var trunks := StaticBody3D.new()
	trunks.collision_layer = FleetArt.PILOT_LAYER
	trunks.collision_mask = 0
	for surface in chunk.get_children():
		var solid := body
		var shape: Shape3D
		var mesh: Mesh
		var transforms: Array[Transform3D] = []
		if surface is MultiMeshInstance3D:
			if surface.multimesh.has_meta("decorative_ground_cover"):
				continue
			mesh = surface.multimesh.mesh
			transforms.assign(surface.multimesh.get_meta("placements"))
			# Only trim distant render batches, never the collision shapes below.
			if VectorArt.graphics_quality < 2 and surface.multimesh.has_meta("ground_model"):
				var low := VectorArt.graphics_quality == 0
				surface.visibility_range_end = 540.0 if low else 960.0
				if surface.material_override == GroundArt.foliage_material:
					surface.visibility_range_end = 270.0 if low else 580.0
			if surface.material_override == GroundArt.foliage_material:
				solid = trunks
				shape = GroundArt.plant_hull(surface.multimesh)
				if shape == null:
					continue
		elif surface is MeshInstance3D and surface.material_override != VectorArt.line_material:
			mesh = surface.mesh
			if mesh.has_meta(&"decorative_ground_cover"):
				continue
			transforms.append(surface.transform)
			var material: Material = surface.material_override
			if material is ShaderMaterial and material.shader == FrontierArt.WATER:
				solid = StaticBody3D.new()
				solid.collision_layer = 1
				solid.collision_mask = 0
				chunk.add_child(solid)
				var water_rid := solid.get_rid()
				waterline_rids.append(water_rid)
				solid.tree_exiting.connect(func(): waterline_rids.erase(water_rid))
		else:
			continue # Screen-space outline strokes are not solid terrain.
		if shape == null:
			if not mesh.has_meta("ground_cover"):
				var cover := mesh.create_trimesh_shape()
				cover.backface_collision = true
				mesh.set_meta("ground_cover", cover)
			shape = mesh.get_meta("ground_cover")
		if solid == body and surface is MultiMeshInstance3D and is_campaign and campaign.sector == "thalassa":
			for placement in transforms:
				var platform := OffshorePlatform.new()
				platform.configure(mesh, placement)
				chunk.add_child(platform)
			chunk.remove_child(surface)
			surface.free()
			continue
		for index in transforms.size():
			var placement := transforms[index]
			var collider := CollisionShape3D.new()
			collider.shape = shape
			collider.transform = placement
			if surface.name == &"UnbrokenTurf":
				collider.name = "UnbrokenTurfCollider"
			elif surface is MultiMeshInstance3D and is_campaign and campaign.sector == "xylo" and absf(-placement.origin.z - XyloArt.SERPENT_TRAVEL) < 230.0:
				collider.set_meta("serpent_scenery", surface)
				collider.set_meta("placement_index", index)
			solid.add_child(collider)
	chunk.add_child(body)
	if trunks.get_child_count() > 0:
		chunk.add_child(trunks)
	else:
		trunks.free()

func _create_ocean() -> void:
	ocean_material = ShaderMaterial.new()
	ocean_age = 0
	_configure_ocean_material()

func _configure_ocean_material() -> void:
	# The orbital globe is still in the screen texture during descent. Reflect
	# local geometry once the flight scene owns the entire background.
	var reflect_scene: bool = launch_approach == null and not settings["reduced_effects"]
	ocean_material.shader = FrontierArt.WATER_REFLECTION if reflect_scene else FrontierArt.WATER
	ocean_material.set_shader_parameter("wave_time", ocean_age)
	if boss != null and boss.tempest_wake != null:
		ocean_material.set_shader_parameter("wake_drive", boss.tempest_wake.drive)
	ocean_material.set_shader_parameter("sun_height", _sun_height())
	ocean_material.set_shader_parameter("storm_glow", 0.0)
	if settings["reduced_effects"]:
		get_world_3d().environment.sky.sky_material.set_shader_parameter("storm_glow", 0.0)

func _bind_ocean(node: Node3D) -> void:
	if ocean_material == null:
		return
	for mesh in node.find_children("*", "MeshInstance3D", true, false):
		if mesh.material_override is ShaderMaterial and mesh.material_override.shader == FrontierArt.WATER:
			mesh.material_override = ocean_material

func _advance_ocean(delta: float) -> void:
	if (surface_flight or launch_approach != null) and not combat_lights.reduced:
		ground_age += delta
		RenderingServer.global_shader_parameter_set("ground_time", ground_age)
	surface_weather.advance(delta)
	GroundArt.foliage_material.set_shader_parameter("wave_time", ocean_age + delta if ocean_material != null else surface_weather.age)
	if ocean_material == null:
		return
	ocean_age += delta
	ocean_material.set_shader_parameter("wave_time", ocean_age)
	var wake: BossEncounter.TempestWake = boss.tempest_wake if boss != null else null
	if wake != null:
		ocean_material.set_shader_parameter("wake_drive", wake.drive)
	if VectorArt.graphics_quality < 2:
		wake = null
	GroundArt.foliage_material.set_shader_parameter(&"wake_drive", wake.drive if wake != null else Vector2.ZERO)
	for turret in turrets:
		turret.ride_swell(ocean_age, wake)
	if ground_branch != null:
		ground_branch.ride_swell(ocean_age, wake)
	for child in get_children():
		if child is WorldEnvironment:
			child.environment.sky.sky_material.set_shader_parameter("weather_time", ocean_age)
	if launch_approach != null:
		for material in launch_approach.ground_shaders:
			if material.shader == FrontierArt.WATER_ARRIVAL:
				material.set_shader_parameter("wave_time", ocean_age)

func _set_canopy_shade(amount: float) -> void:
	if is_equal_approx(amount, canopy_shade):
		return
	canopy_shade = amount
	RenderingServer.global_shader_parameter_set("sector_ambient", _sector_illumination())

func _sector_illumination() -> Vector3:
	var active := is_campaign and campaign != null and campaign.phase != "market"
	var tint: Vector3 = SKY_LIGHT[campaign.sky_quarter] if active else Vector3.ONE
	return tint * Vector3.ONE.lerp(Vector3(0.18, 0.23, 0.33), canopy_shade)

func _sun_height() -> float:
	if is_campaign and campaign != null and campaign.phase != "market":
		return [-0.015, 0.08, 0.25, -0.55][campaign.sky_quarter]
	return 0.25

func _set_daylight(air: float) -> void:
	# A low sun grazes vertical faces. The night side picks up the cooler
	# secondary source, never a sun shining through the ground.
	var height := _sun_height()
	var night := height < -0.10
	var key := Vector3(0.62, 0.53, -0.38) if night else Vector3(-0.44, height, -1.0)
	var on_course := is_campaign and campaign != null and campaign.phase != "market"
	var weight := lerpf(0.35, 1.0, air) if on_course else 0.0
	key = STUDIO_KEY.normalized().slerp(key.normalized(), weight).normalized()
	RenderingServer.global_shader_parameter_set("sector_key", key)
	high_sun_light.basis = Basis.looking_at(-key, Vector3.UP)
	high_rim_light.basis = Basis.looking_at(Vector3(key.x, -0.28, key.z).normalized(), Vector3.UP)
	var sun := Color("#b3c7ea") if night else Color("#ffc194").lerp(Color("#fff3e4"), smoothstep(0, 0.24, height))
	high_sun_light.light_color = Color("#fff1dc").lerp(sun, weight)
	high_sun_light.light_energy = lerpf(0.29, 0.066 if night else 0.25, weight)
	high_rim_light.light_color = Color("#adc5de").lerp(_haze_profile()[0].lightened(0.38), weight * 0.36)
	high_rim_light.light_energy = lerpf(0.16, 0.045 if night else 0.12, weight)

func _apply_sector_light() -> void:
	var active := is_campaign and campaign != null and campaign.phase != "market"
	_set_daylight(1.0 if surface_flight else 0.0)
	RenderingServer.global_shader_parameter_set("sector_ambient", _sector_illumination())
	var sky: ShaderMaterial = get_world_3d().environment.sky.sky_material
	sky.set_shader_parameter("sun_height", _sun_height())
	var haze: Color = _haze_profile()[0]
	sky.set_shader_parameter("horizon_haze", Vector3(haze.r, haze.g, haze.b))
	if ocean_material != null:
		ocean_material.set_shader_parameter("sun_height", _sun_height())
		if launch_approach != null:
			for water in launch_approach.ground_shaders:
				if water.shader == FrontierArt.WATER_ARRIVAL:
					water.set_shader_parameter("sun_height", _sun_height())
	headlamp.visible = active and campaign.headlight

func _set_ground_environment(ground: bool, update_sky: bool = true) -> void:
	surface_flight = ground
	_apply_sector_light()
	surface_weather.configure(campaign.sector if is_campaign and campaign != null else "ignis", ground, settings["reduced_effects"])
	var icy: bool = is_campaign and campaign != null and campaign.sector == "cryo"
	var urban: bool = is_campaign and campaign != null and campaign.sector == "vespera"
	var swamp: bool = is_campaign and campaign != null and campaign.sector == "xylo"
	if update_sky:
		_set_sky_mix(1.0 if icy else 0.0, 1.0 if urban else 0.0, 1.0 if swamp else 0.0, 1.0 if is_campaign and campaign.sector == "thalassa" else 0.0, 1.0 if is_campaign and campaign.sector == "kharon" else 0.0)
		_set_sky_planet_visibility(0.0 if ground or (is_campaign and campaign != null and campaign.phase in ["market", "launch"]) else 1.0)
	for child in get_children():
		if child is WorldEnvironment:
			child.environment.fog_enabled = ground
			var system := campaign.voyage.system_id if is_campaign and campaign != null and campaign.voyage.enabled else -1
			preload("res://scripts/system_sky.gd").apply(child.environment.sky.sky_material, system)
			child.environment.sky.sky_material.set_shader_parameter("atmosphere_mix", 1.0 if ground else 0.0)
			child.environment.fog_density = _sector_extinction() if ground else 0.0
			child.environment.fog_light_color = _sector_fog()

func _haze_profile() -> Array:
	return HAZE[campaign.sector if is_campaign and campaign != null else "ignis"]

func _sector_extinction() -> float:
	var density: float = _haze_profile()[1]
	var quarter: int = campaign.sky_quarter if is_campaign and campaign != null else 2
	return density * [1.16, 1.06, 1.0, 1.13][quarter]

func _sector_fog() -> Color:
	var fog: Color = _haze_profile()[0]
	var tint: Vector3 = SKY_LIGHT[campaign.sky_quarter] if is_campaign and campaign != null and campaign.phase != "market" else Vector3.ONE
	# Mix scattered light in linear space so the last ridge keeps some
	# skylight on the night side without lifting the foreground blacks.
	var fill := Color(tint.x, tint.y, tint.z).lerp(Color.WHITE, 0.024)
	return (fog.srgb_to_linear() * fill).linear_to_srgb()

func _set_sky_mix(value: float, city_value: float = 0.0, swamp_value: float = 0.0, ocean_value: float = 0.0, desert_value: float = 0.0) -> void:
	sky_icy_mix = value
	sky_city_mix = city_value
	sky_swamp_mix = swamp_value
	sky_ocean_mix = ocean_value
	sky_desert_mix = desert_value
	for child in get_children():
		if child is WorldEnvironment:
			child.environment.sky.sky_material.set_shader_parameter("icy_mix", value)
			child.environment.sky.sky_material.set_shader_parameter("city_mix", city_value)
			child.environment.sky.sky_material.set_shader_parameter("swamp_mix", swamp_value)
			child.environment.sky.sky_material.set_shader_parameter("ocean_mix", ocean_value)
			child.environment.sky.sky_material.set_shader_parameter("desert_mix", desert_value)

func _set_sky_planet_visibility(value: float) -> void:
	sky_planet_visibility = value
	for child in get_children():
		if child is WorldEnvironment:
			child.environment.sky.sky_material.set_shader_parameter("planet_visibility", value)

func _request_new_campaign() -> void:
	if FileAccess.file_exists(normal_save_path):
		var start := "Start at Astra Berth 4 with your grounded Rook and 0 CR. Work up from the galley to the hangar and pay 60 CR for repairs."
		hud.show_notice("REPLACE SAVED OPERATION?", start + "\nYour automatic checkpoint will be replaced. Named saves remain available.", [
			{"label": "START AT ASTRA", "action": _start_voyage},
			{"label": "CANCEL", "action": show_title}])
	else:
		_start_voyage()

func _start_voyage() -> void:
	var next := CampaignState.new()
	next.start_voyage(true)
	computer_voice.stop_speech(true)
	infinite_ammo = false
	one_hit_kill = false
	zero_heat = false
	choosing_new_operation = false
	store = CampaignStore.new(normal_save_path)
	if _save_campaign(next, _start_voyage):
		_resume_checkpoint()

func _open_sector_map(new_operation: bool) -> void:
	if not new_operation and (campaign == null or (campaign.ship.is_empty() and campaign.voyage.work.registered)):
		_show_market("Obtain a replacement ship before choosing a departure.")
		return
	choosing_new_operation = new_operation
	hud.show_sector_map(null if new_operation else campaign)

func _bind_cantina(audio: CantinaAudio) -> void:
	audio.set_level(int(settings.voice_volume), bool(settings.mute) or automated_session or not automation.is_empty(), int(settings.crowd_volume))
	cantina_levels_changed.connect(audio.set_level)
	audio.speaking_changed.connect(_on_cantina_speech)

func _on_cantina_speech(active: bool) -> void:
	_cantina_speaking = active
	# A pilot addressing a local takes priority over the docking message.
	if active and is_instance_valid(computer_voice) and computer_voice.mix_speaking:
		computer_voice.stop_speech(false, true)
	_mix_dialogue(is_instance_valid(computer_voice) and computer_voice.mix_speaking)

func _mix_dialogue(radio: bool) -> void:
	if is_instance_valid(sound):
		sound.set_ducked(radio or _cantina_speaking)
	if is_instance_valid(music):
		music.set_ducked(radio or _cantina_speaking)

func _choose_sector(destination: String) -> void:
	if not SectorCatalog.AVAILABLE.has(destination):
		hud.show_message("THAT SECTOR IS STILL IN DEVELOPMENT")
		return
	if choosing_new_operation and mode == Mode.TITLE:
		_new_campaign(destination)
	elif mode == Mode.MARKET:
		_depart_market(destination)
	else:
		hud.show_message("SECTOR SELECTION REQUIRES THE BRIEFING OR ASTRA MARKET")

func _new_campaign(destination: String = "ignis") -> void:
	if not SectorCatalog.AVAILABLE.has(destination):
		hud.show_message("THAT SECTOR IS STILL IN DEVELOPMENT")
		return
	choosing_new_operation = false
	computer_voice.stop_speech(true)
	computer_voice.pause_speech(false)
	infinite_ammo = false
	one_hit_kill = false
	store = CampaignStore.new(normal_save_path)
	var next := CampaignState.new()
	next.sector = destination
	next.select_sky(Time.get_time_dict_from_system().second)
	next.phase = "launch"
	next.assisted = not automation.is_empty()
	if not automation.is_empty():
		next.ship = automation_ship
		next.primary_level = automation_primary
		next.hull = next.hull_capacity()
		next.shields = next.shield_capacity()
		if automation_tour > 1:
			print("AUTOMATION_FIXTURE: prior-tour completion baseline for capped-health playtest")
			next.tour = automation_tour
			next.replays_unlocked = true
			next.stats["sorties"] = (automation_tour - 1) * SectorCatalog.AVAILABLE.size()
			next.tour_start = next.totals()
	_launch_selected(next, false)

func _continue_campaign() -> void:
	computer_voice.stop_speech(true)
	computer_voice.pause_speech(false)
	infinite_ammo = false
	one_hit_kill = false
	store = CampaignStore.new(normal_save_path)
	if store.load_game() != OK:
		push_error(store.message)
		hud.show_notice("CANNOT RESUME", store.message, [{"label": "BACK", "action": show_title}])
		return
	campaign = store.state
	var migrated := store.migrated
	if migrated and not _save_campaign(campaign, _continue_campaign):
		return
	_resume_checkpoint()
	if migrated:
		hud.show_message("OLDER SAVE LOADED / EXISTING PROGRESS PRESERVED")

func _resume_checkpoint(fresh := false) -> void:
	hud.reset_station()
	is_campaign = true
	god_mode = false
	if campaign.voyage.run in campaign.voyage.SHIFTS:
		_begin_shift(campaign.voyage.run)
		return
	if campaign.voyage.run == "surface":
		_open_expedition()
		return
	if campaign.voyage.run == "customs":
		_inspection()
		return
	if campaign.voyage.run == "jail":
		_serve_sentence()
		return
	if campaign.phase == "market":
		if fresh and campaign.voyage.ready(campaign):
			_begin_port_arrival(false)
			return
		if not campaign.voyage.work.registered:
			hud.station_tab = "sector"
		elif not campaign.ship.is_empty() and campaign.tour_result.is_empty():
			_reset_hangar_overview()
			hud.station_tab = "sector" if campaign.voyage.enabled else "hangar"
		else:
			hud.station_tab = "market"
		_show_market()
		if campaign.voyage.work.registered:
			_voice_event("recovery" if campaign.last_result == "ejected" else "docking")
	else:
		_load_phase(fresh and EncounterTransit.applies(campaign))

func _port_order(action: String, arg: Variant, count: int) -> void:
	if mode != Mode.MARKET or not is_campaign:
		return
	if action == "next_tune":
		music.next_tune()
		return
	if action == "shift":
		_begin_shift(arg)
		return
	if not campaign.voyage.work.registered:
		if action == "buy" and arg == campaign.voyage.work.clearance_item():
			_market_purchase(arg)
		return
	if not campaign.voyage.ready(campaign):
		return
	if action in ["sunday", "relief"] and not sunday_pay:
		return
	match action:
		"dismiss_tip":
			hud.first_ship_tip = false
			hud.port_console.first_ship_tip = false
			hud.port_console.refresh(campaign)
			return
		"rescue":
			_depart_market(arg)
			return
		"relief":
			_depart_market(arg, true)
			return
		"target_planet":
			_on_station_tab_requested("system")
			hud.port_console._choose_on_map(arg)
			return
	var next := campaign.copy()
	var v := next.voyage
	var error := ""
	match action:
		"jump": error = v.jump(next, arg)
		"plot":
			if arg != -1 and not v.known(arg):
				return
			v.waypoint = arg
			v.message = "Waypoint cleared." if arg == -1 else "Course plotted to %s." % Atlas.name_for(arg)
		"visit": error = v.visit(next, arg)
		"buy":
			var cost := next.price(arg)
			error = next.purchase(arg)
			var name_on_receipt: String = FlightHUD.PortConsole.EQUIPMENT[arg][0] if arg in FlightHUD.PortConsole.EQUIPMENT else str(arg).capitalize()
			v.message = "%s   /   Paid %d CR." % [name_on_receipt, cost]
		"trade": error = v.trade(next, arg, count)
		"sunday": error = v.sunday_order(next, arg)
		"pod": error = v.resolve_pod(next, arg)
		"fuel": error = v.refuel(next, arg)
		"accept": error = v.accept(next, arg)
		"enlist": error = v.board.enlist(v, arg)
		"resign": error = v.board.resign(v)
		"sign": error = v.board.sign(next, arg)
		"deliver":
			if v.board.active.get("task") not in ["scrap", "meds", "ore"] or v.board.target() != v.system_id:
				return
			if v.cargo.get(v.board.active.task, 0) < 2:
				error = "Bring both tonnes to the dock before handing them over."
			else:
				v.board.settle(next)
		"observe": error = v.board.inspect_departures(v)
		"intercept": error = v.intercept(next, arg)
		"abandon":
			if not v.contract.is_empty():
				v.abandon()
			else:
				v.board.cancel(v, "Posting abandoned.")
		"mining", "surface": error = v.begin_run(next, action)
		_: return
	if not error.is_empty():
		hud.port_console.refresh(campaign, error)
		SynthAudio.play_ui(get_tree(), "ui_denied")
		return
	_commit_port(next, action, arg if action == "buy" else "")

func _commit_port(next: CampaignState, action: String, fitting := "") -> void:
	var retrying := mode == Mode.SAVE_ERROR
	var promoted := next.voyage.work.grade() > campaign.voyage.work.grade()
	var previous_board := campaign.voyage.board
	var previous_route := campaign.voyage.sunday
	if not _save_campaign(next, _commit_port.bind(next, action, fitting)):
		return
	var v := campaign.voyage
	if action == "sunday" and next.line_run():
		_resume_checkpoint()
		return
	if action == "sunday":
		hud.first_ship_tip = false
		if is_instance_valid(hud.port_console):
			hud.port_console.first_ship_tip = false
	if action == "jump":
		hud.reset_station()
		mode = Mode.JUMP
		var transit := JumpTransit.new()
		_overlay(transit)
		transit.arrived.connect(_arrive)
		transit.setup(v.departure / 10, v.system_id, v.fuel, settings.reduced_effects)
		sound.play_cue("hyperspace")
		return
	if action in ["surface", "mining", "intercept", "customs"]:
		_resume_checkpoint(true)
		return
	if action == "visit":
		_begin_port_arrival(true)
		return
	if retrying or not is_instance_valid(hud.port_console) or not hud.port_console.is_inside_tree():
		hud.station_tab = "sector"
		_show_market()
		if action == "shift" and v.work.registered:
			hud.port_console.open("work" if _shift_kind in ["hallway", "hangar"] else "cantina", _shift_kind)
		elif promoted:
			hud.port_console.introduce_post()
	else:
		mode = Mode.MARKET
		hud.refresh_live_hull(campaign, false)
		if action in ["trade", "buy", "fuel", "pod", "shift", "sunday"]:
			hud.port_views.receipt_page = hud.port_console.page
		else:
			hud.port_views.erase("receipt_page")
		hud.port_console.refresh(campaign)
		if action == "plot":
			_on_station_tab_requested("chart")
			hud.port_console._show_detail("route")
			if v.waypoint >= 0:
				hud.port_console._choose_on_map(v.waypoint, true)
	if sunday_pay and action == "enlist" and previous_board.navy == -1 and v.board.navy in [0, 1]:
		var returning := previous_board.service[v.board.navy] > 0
		var caption := computer_voice.sunday_enlistment(v.board.navy, returning)
		hud.port_console.status.text = "Penny: " + caption
	elif sunday_pay and action == "resign":
		computer_voice.cancel_group("sunday_enlistment")
	if action == "buy" and station is StationHangar:
		station.set_player_hull_damage(1.0 - campaign.hull / campaign.hull_capacity())
	if action in ["buy", "fuel", "trade", "accept", "sign", "shift"]:
		SynthAudio.play_ui(get_tree(), "market_purchase")
	if action == "sunday" and previous_route != null and previous_route.jo != null and v.sunday.jo != null \
			and previous_route.jo.phase == SundayLine.Phase.UNLOADED and v.sunday.jo.phase == SundayLine.Phase.CHOICE \
			and not automated_session and automation.is_empty():
		computer_voice.sunday_line(27, "Penny", SundayLine.RADIO[27][1], "sunday_line")
	if action == "buy":
		if fitting in ["shield", "armor", "cooling", "tractor", "headlight"]:
			_voice_event("upgrade")
		_start_installation(fitting)
	elif previous_route != null and not automated_session and automation.is_empty() and SundayCinema.enabled():
		var code := ""
		if action == "trade" and previous_route.photos.size() == 5 and v.sunday.photos.size() == 6:
			code = "A2"
		elif action == "sunday" and previous_route.nell == null and v.sunday.nell != null:
			code = "B1"
		elif action == "sunday" and previous_route.sol == null and v.sunday.sol != null:
			code = "C1"
		elif action == "trade" and previous_route.sol != null and previous_route.sol.receipts.size() == 5 and v.sunday.sol.receipts.size() == 6:
			code = "C2"
		elif action == "sunday" and previous_route.jo == null and v.sunday.jo != null:
			code = "D1"
		elif action == "sunday" and previous_route.jo != null and previous_route.jo.phase == SundayLine.Phase.CLINIC \
				and v.sunday.jo.phase == SundayLine.Phase.COMPLETE:
			code = "D2"
			_on_station_tab_requested("chart")
		if code.is_empty():
			return
		await _play_sunday_cinema(code, true, campaign.ship)
		if code == "D2" and is_instance_valid(hud.port_console):
			hud.port_console.status.text = "Penny: Captain. We appear to be making a living.    /    Tuesday standby +1 CR"
			computer_voice.sunday_line(32, "Penny", SundayLine.RADIO[32][1], "sunday_line")

func _start_installation(item: String) -> void:
	if item not in Installation.PARTS or not station is StationHangar or station.player_berth_ship == null:
		return
	fitting_focus = get_viewport().gui_get_focus_owner()
	fitting_cockpit = $CockpitArtworkLayer.visible
	hud.hide()
	$CockpitArtworkLayer.hide()
	mode = Mode.INSTALL
	installation = Installation.new()
	installation.finished.connect(_finish_installation, CONNECT_ONE_SHOT)
	installation.setup(station, item, campaign.ship)
	if automation == "--campaign-test":
		_finish_installation()

func _finish_installation() -> void:
	if installation == null:
		return
	camera.make_current()
	installation.queue_free()
	installation = null
	mode = Mode.MARKET
	$CockpitArtworkLayer.visible = fitting_cockpit
	hud.show()
	if is_instance_valid(fitting_focus) and fitting_focus.is_visible_in_tree():
		fitting_focus.grab_focus()
	fitting_focus = null

func _overlay(content: Control) -> void:
	modal = CanvasLayer.new()
	modal.layer = 5
	add_child(modal)
	modal.add_child(content)

func _close_overlay() -> void:
	if modal != null:
		modal.process_mode = Node.PROCESS_MODE_DISABLED
		modal.hide()
		modal.queue_free()
		modal = null

func _arrive() -> void:
	# Keep the last jump frame behind the fade until the cockpit is ready.
	if not EncounterTransit.applies(campaign):
		_close_overlay()
	_resume_checkpoint(true)

var _shift_kind := ""
const SHIFTS := {
	"dishes": preload("res://scripts/dish_station.gd"),
	"tables": preload("res://scripts/cantina_shift.gd"),
	"hallway": preload("res://scripts/hallway_shift.gd"),
	"hangar": preload("res://scripts/deckhand_shift.gd"),
}

func _begin_shift(kind: String) -> void:
	var v := campaign.voyage
	if not v.can_work(campaign, kind) or modal != null:
		return
	_shift_kind = kind
	mode = Mode.SHIFT
	var shift: Control = SHIFTS[kind].new()
	computer_voice.stop_speech(true)
	hud.hide()
	_overlay(shift)
	_bind_cantina(shift.sound)
	shift.finished.connect(_shift_paid)
	shift.pause_requested.connect(_pause_shift)
	shift.checkpoint.connect(_shift_checkpoint.bind(kind))
	if kind == "dishes":
		shift.setup(kind, v.shift_seed(), v.shift, v.here().story, v.cantina_draw, v.station_cast_key())
	elif kind == "tables":
		shift.setup(kind, v.shift_seed(), settings.reduced_effects, v.shift, v.here().story, v.cantina_draw, v.station_cast_key())
	else:
		shift.setup(kind, v.shift_seed(), settings.reduced_effects, v.shift)

func _pause_shift() -> void:
	if mode != Mode.SHIFT or modal == null or modal.has_node("ShiftPause"):
		return
	var shift := modal.get_child(0) as Control
	shift.process_mode = Node.PROCESS_MODE_DISABLED
	var report: Dictionary = shift.snapshot()
	var wages: int = shift.job.pay()
	var preview := campaign.voyage.Work.new()
	preview.reputation = campaign.voyage.work.reputation
	preview.grounded = campaign.voyage.work.grounded
	var receipt := preview.settle(_shift_kind, report, wages)
	var center := CenterContainer.new()
	center.name = "ShiftPause"
	modal.add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var panel := PanelContainer.new()
	panel.theme = hud.theme
	panel.custom_minimum_size.x = 690
	center.add_child(panel)
	var stack := hud._inset(panel, 16, 24)
	hud._add_label(stack, "Shift paused", 32, Color.WHITE)
	hud._add_label(stack, "If you clock out now", 19, FlightHUD.CYAN)
	hud._add_label(stack, receipt, 20, Color.WHITE).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if not campaign.voyage.work.registered:
		var goal := "Rook repair" if preview.grounded else "First ship"
		hud._add_label(stack, "%s   /   %d of %d REP" % [goal, preview.reputation, preview.SIGNATURE], 18, FlightHUD.AMBER)
	hud._primary(hud._add_button(stack, "RESUME SHIFT", _resume_shift))
	hud._add_button(stack, "CLOCK OUT", func() -> void:
		if panel.is_visible_in_tree():
			if _shift_kind == "dishes":
				shift._finish()
			else:
				shift._clock_out())

func _resume_shift() -> void:
	var center := modal.get_node("ShiftPause")
	modal.remove_child(center)
	center.queue_free()
	modal.get_child(0).process_mode = Node.PROCESS_MODE_INHERIT

func _shift_checkpoint(state: Dictionary, kind: String) -> void:
	if mode != Mode.SHIFT or modal == null:
		return
	# Commit the shift without settling the tips or the contract clock.
	# The result is applied once when the player clocks out.
	var next := campaign.copy()
	next.voyage.run = kind
	next.voyage.shift = state.duplicate(true)
	if store.save_game(next) != OK:
		push_warning("Station checkpoint unavailable. " + store.message)
		return
	campaign = next
	hud.campaign = next

func _shift_paid(credits: int) -> void:
	if mode != Mode.SHIFT or modal == null or credits != modal.get_child(0).job.pay():
		return
	# The final interaction may have happened since the last checkpoint.
	var report: Dictionary = modal.get_child(0).snapshot()
	_close_overlay()
	hud.show()
	_set_pointer(false)
	var next := campaign.copy()
	next.voyage.run = ""
	next.voyage.shift.clear()
	next.voyage.shift_count += 1
	next.voyage.board.elapsed += report.elapsed
	next.reward(credits)
	var receipt := next.voyage.work.settle(_shift_kind, report, credits)
	next.voyage.message = ""
	next.voyage.board.settle(next)
	next.voyage.message = (receipt + "   " + next.voyage.message).strip_edges()
	_commit_port(next, "shift")

func _inspection(status := "") -> void:
	mode = Mode.JUMP
	_set_pointer(false)
	var v := campaign.voyage
	var list := PackedStringArray()
	for good in v.cargo:
		if v.banned(v.system_id, good):
			list.append("%d t of %s" % [v.cargo[good], v.GOODS[good][0]])
	hud.show_notice("CUSTOMS   /   " + Atlas.name_for(v.system_id).to_upper(),
		"Port control requests a scan. Restricted cargo includes %s.\n%s" % [", ".join(list), status], [
			{"label": "SURRENDER RESTRICTED CARGO", "action": _clearance.bind("surrender")},
			{"label": "PAY THE INSPECTOR   /   %d CR" % v.bribe_cost(), "action": _clearance.bind("bribe")},
			{"label": "EVADE THE SCAN", "action": _evade_scan},
			{"label": "BREAK THE CORDON", "action": _clearance.bind("run")}])

func _evade_scan() -> void:
	if modal != null or campaign.voyage.run != "customs":
		return
	var challenge := preload("res://scripts/customs_run.gd").new()
	_overlay(challenge)
	challenge.ship = campaign.ship
	challenge.reduced_effects = settings.reduced_effects
	challenge.finished.connect(_scan_result, CONNECT_ONE_SHOT)
	challenge.setup(Atlas.roll(campaign.voyage.system_id, 404 + campaign.voyage.jumps, 1000000))

func _scan_result(escaped: bool) -> void:
	if escaped:
		_close_overlay()
	_clearance("evaded" if escaped else "caught")
	if mode == Mode.SAVE_ERROR:
		_close_overlay()

func _serve_sentence() -> void:
	mode = Mode.JUMP
	_set_pointer(false)
	var v := campaign.voyage
	# Clear the inspection choices even on a resumed booking. The arrest
	# and the contract clock were saved together when the beam hit.
	hud.show_notice("CUSTOMS DETENTION", v.message, [])
	if modal != null:
		var scan := modal.get_child(0)
		await scan.show_lock()
		if not is_instance_valid(scan) or campaign.voyage != v:
			return
		_close_overlay()
	var cell := preload("res://scripts/customs_jail.gd").new()
	_overlay(cell)
	cell.booked.connect(func() -> void:
		cell.caption = computer_voice.approach_call("arrest"), CONNECT_ONE_SHOT)
	cell.released.connect(_release_from_custody, CONNECT_ONE_SHOT)
	cell.setup(v.here().port, v.message, settings.reduced_effects)

func _release_from_custody() -> void:
	_close_overlay()
	computer_voice.cancel_group("approach")
	_clearance("release")
	if mode in [Mode.MARKET, Mode.TRANSITION]:
		passage_veil.color.a = 1.0
		if mode == Mode.MARKET:
			_shade_passage(false)

func _clearance(decision: String) -> void:
	if mode != Mode.JUMP or (modal != null and decision != "caught"):
		return
	var next := campaign.copy()
	var error := next.voyage.customs(next, decision)
	if not error.is_empty():
		_inspection(error)
	else:
		_commit_port(next, "customs")

func _open_expedition() -> void:
	mode = Mode.EXPEDITION
	docked = false
	_set_pointer(false)
	_clear_stage()
	sound.stop_all()
	computer_voice.stop_speech(true)
	hud.hide()
	$CockpitArtworkLayer.hide()
	var v := campaign.voyage
	surface_started = v.board.elapsed
	var orders := {}
	if v.board.at_site(v.system_id, v.orbit):
		orders = {"kind": v.board.active.kind, "remaining": v.board.remaining(), "hull": campaign.hull,
			"shields": campaign.shields, "max_hull": campaign.hull_capacity(), "max_shields": campaign.shield_capacity()}
	expedition = PlanetExpedition.new()
	add_child(expedition)
	expedition.camera_changed.connect(func(chase: bool) -> void: _change_setting("chase_camera", chase))
	expedition.cargo_requested.connect(_open_hold)
	expedition.checkpoint.connect(_surface_checkpoint)
	expedition.exit_requested.connect(_surface_checkpoint.bind("title"))
	expedition.returned.connect(_surface_checkpoint.bind("return"))
	expedition.setup(v.here(), v.expedition, v.surface_target(), campaign.ship, campaign.autopilot,
		campaign.primary_level, settings.get("chase_camera", false), COCKPITS[campaign.ship], orders,
		int(v.surveys.get(str(v.system_id * 10 + v.orbit), 0)))

func _surface_checkpoint(data: Dictionary, destination := "") -> void:
	if expedition == null or campaign.voyage.run != "surface":
		return
	var next := campaign.copy()
	var v := next.voyage
	var op: Dictionary = data.operation
	v.board.elapsed = surface_started + expedition.elapsed
	if not op.is_empty():
		var old: Dictionary = v.expedition.get("operation", {})
		next.hull_damage += maxf(0.0, op.damage - float(old.get("damage", 0)))
		next.hull = op.hull
		next.shields = op.shields
		v.board.elapsed = v.board.started + v.board.active.limit - op.remaining
	v.expedition = data.duplicate(true)
	var key := str(v.system_id * 10 + v.orbit)
	v.surveys[key] = int(v.surveys.get(key, 0)) | int(data.surveyed)
	if destination == "return":
		if next.hull <= 0.0:
			next.eject()
		else:
			v.finish_run(next, data.completed_site)
	if destination.is_empty():
		if store.save_game(next) == OK:
			campaign = next
			hud.campaign = next
		else:
			expedition._hint("Save failed. " + store.message)
		return
	expedition.queue_free()
	expedition = null
	$CockpitArtworkLayer.show()
	hud.show()
	_finish_surface_save(next, destination)

func _finish_surface_save(next: CampaignState, destination: String) -> void:
	if not _save_campaign(next, _finish_surface_save.bind(next, destination)):
		return
	if destination == "title":
		show_title()
	elif not next.ship.is_empty():
		_begin_port_arrival(true)
	else:
		hud.reset_station()
		hud.station_tab = "market"
		_show_market()

func _open_hold() -> void:
	if passage != null:
		return
	if not is_campaign or not campaign.voyage.enabled or mode not in [Mode.FLIGHT, Mode.PAUSE, Mode.EXPEDITION]:
		return
	hold_origin = mode
	mode = Mode.HOLD
	fire_armed = false
	_set_pointer(false)
	sound.pause_sounds(true)
	computer_voice.pause_speech(true)
	var manifest := CargoManifest.new()
	_overlay(manifest)
	manifest.discard.connect(_discard.bind(manifest))
	manifest.closed.connect(_close_hold)
	manifest.setup(campaign)

func _discard(good: String, quantity: int, manifest: CargoManifest) -> void:
	if mode != Mode.HOLD:
		return
	var in_space := _can_checkpoint_space() and campaign.phase != "market"
	var next := _snapshot() if in_space else campaign.copy()
	var error := next.voyage.jettison(good, quantity)
	if not error.is_empty():
		manifest.refresh(campaign, error)
		return
	# Story routes checkpoint at phase boundaries. Do not preserve a live
	# pickup in a phase that will replay, but do preserve a discarded stack.
	var checkpoint := next
	if not in_space and hold_origin != Mode.EXPEDITION:
		var old := CampaignStore.new(store.path)
		if old.load_game() != OK:
			manifest.refresh(campaign, old.message)
			return
		checkpoint = old.state
		var removed := mini(quantity, checkpoint.voyage.cargo.get(good, 0))
		if removed:
			checkpoint.voyage.jettison(good, removed)
	if store.save_game(checkpoint) != OK:
		manifest.refresh(campaign, store.message)
		return
	campaign = next
	hud.campaign = next
	if in_space:
		mission_world.defeated = next.voyage.defeated
	manifest.confirm = ""
	manifest.refresh(campaign, next.voyage.message)

func _close_hold() -> void:
	if mode != Mode.HOLD:
		return
	_close_overlay()
	mode = hold_origin
	if mode == Mode.EXPEDITION:
		expedition.resume_cockpit()
	elif mode == Mode.FLIGHT:
		_set_pointer(true, true)
		sound.pause_sounds(false)
		computer_voice.pause_speech(false)

func _open_named_games() -> void:
	if mode not in [Mode.MARKET, Mode.PAUSE, Mode.TITLE]:
		return
	if mode == Mode.MARKET:
		_remember_station("saves")
		_on_hangar_view_toggled(false)
	named_games_origin = mode
	hud.save_draft = ""
	hud.selected_slot = ""
	mode = Mode.NAMED_GAMES
	_named_games_menu()

func _named_games_menu(status: String = "") -> void:
	var docked_state: CampaignState = campaign if (is_campaign and named_games_origin == Mode.MARKET) else null
	hud.show_named_games(store.slot_names(), is_campaign, status, _save_named_game, _request_named_load, _close_named_games, docked_state)

func _close_named_games() -> void:
	if mode != Mode.NAMED_GAMES:
		return
	mode = named_games_origin
	if mode == Mode.MARKET:
		_station_back()
	elif mode == Mode.TITLE:
		show_title()
	else:
		hud.show_menu("pause", settings)

func _save_named_game(text: String, overwrite: bool = false) -> void:
	var label := text.strip_edges()
	var slot := store.named_slot(label)
	if slot == null or not is_campaign:
		_named_games_menu("Enter a name using letters, numbers, spaces, - or _.")
		return
	if FileAccess.file_exists(slot.path) and not overwrite:
		hud.show_notice("OVERWRITE NAMED GAME?", "Replace \"%s\" with this checkpoint?" % label, [
			{"label": "OVERWRITE", "action": _save_named_game.bind(label, true)},
			{"label": "CANCEL", "action": _named_games_menu}])
		return
	# A named save of a live encounter must not depend on the autosave
	# being writable. Scripted phases still roll back to their boundary.
	var state: CampaignState
	if named_games_origin == Mode.PAUSE and resume_mode == Mode.FLIGHT and _can_checkpoint_space():
		state = _snapshot()
	else:
		var checkpoint := CampaignStore.new(store.path)
		if checkpoint.load_game() != OK:
			_named_games_menu(checkpoint.message)
			return
		state = checkpoint.state
		if named_games_origin == Mode.MARKET and state.operation_id == campaign.operation_id:
			state.voyage.chart_view = campaign.voyage.chart_view.duplicate()
	if slot.save_game(state) != OK:
		_named_games_menu(slot.message)
	else:
		_named_games_menu("Saved: " + label)

func _request_named_load(label: String) -> void:
	hud.show_notice("LOAD NAMED GAME?", "Load \"%s\" and replace the current automatic checkpoint? Unsaved flight progress will be lost." % label, [
		{"label": "LOAD GAME", "action": _load_named_game.bind(label)},
		{"label": "CANCEL", "action": _named_games_menu}])

func _load_named_game(label: String) -> void:
	var slot := store.named_slot(label)
	if slot == null or slot.load_game() != OK:
		_named_games_menu("Invalid save name." if slot == null else slot.message)
		return
	if store.save_game(slot.state) != OK:
		_named_games_menu(store.message)
		return
	computer_voice.stop_speech(true)
	computer_voice.pause_speech(false)
	zero_heat = false
	infinite_ammo = false
	one_hit_kill = false
	sequence = ""
	hud.in_transit = false
	campaign = slot.state
	if campaign.phase == "market":
		_clear_stage()
	_resume_checkpoint()

func _save_campaign(next: CampaignState, retry: Callable) -> bool:
	if store.save_game(next) != OK:
		mode = Mode.SAVE_ERROR
		SynthAudio.play_ui(get_tree(), "ui_denied")
		_set_pointer(false)
		push_error(store.message)
		hud.show_notice("CHECKPOINT COULD NOT BE SAVED", store.message + "\nThe previous checkpoint remains in place.", [
			{"label": "RETRY SAVE", "action": retry},
			{"label": "TITLE / DISCARD UNSAVED PHASE PROGRESS", "action": show_title}])
		return false
	campaign = next
	hud.campaign = campaign
	if not store.migration_backup_path.is_empty():
		hud.show_message("PRE-UPGRADE CAMPAIGN BACKUP PRESERVED")
	return true

func _snapshot() -> CampaignState:
	var next: CampaignState = campaign.copy()
	if mission_world != null and (campaign.phase == "orbit" or campaign.voyage.run == "mining"):
		next.voyage.defeated.assign(mission_world.defeated)
		if next.voyage.enabled:
			next.voyage.flight_systems = flight.system_checkpoint()
		if next.voyage.encounter == "trader":
			next.voyage.canisters.clear()
			for pickup in mineral_pickups:
				if pickup.active and pickup.needs_scoops():
					var offset := camera.to_local(pickup.global_position)
					next.voyage.canisters[pickup.good] = {"x": offset.x, "y": offset.y, "z": offset.z,
						"age": pickup.age, "lifetime": pickup.lifetime}
		if campaign.voyage.run == "mining":
			next.voyage.belt_distance = minf(flight.distance, MissionWorld.MINING_DISTANCE)
	next.hull = flight.hull
	next.shields = flight.shields
	next.ammo = flight.ammo
	next.power_mode = flight.power_mode
	return next

func _can_checkpoint_space() -> bool:
	return is_campaign and campaign.voyage.enabled and line_escort == null and mission_world != null and flight.hull > 0.0 and (campaign.phase == "orbit" or campaign.voyage.run == "mining")

func _save_space_progress() -> void:
	# An in-flight checkpoint must not replace the live arrays used by
	# MissionWorld. Restore kills/deposits and cargo as one transaction.
	if _can_checkpoint_space() and store.save_game(_snapshot()) != OK:
		hud.show_message("CHECKPOINT UNAVAILABLE / " + store.message)

func _checkpoint_escort_hit() -> void:
	if _can_checkpoint_space():
		_save_space_progress()
		return
	# Boss fights and the clinic belt restart at their phase boundary. Apply
	# only the escort consequences there. Replaying the phase must not duplicate
	# new salvage, combat score, repairs or enemy kills.
	var checkpoint := CampaignStore.new(store.path)
	if checkpoint.load_game() != OK:
		hud.show_message("CHECKPOINT UNAVAILABLE / " + checkpoint.message)
		return
	var saved := checkpoint.state
	if saved.operation_id != campaign.operation_id or saved.sortie_id != campaign.sortie_id or saved.phase != campaign.phase:
		hud.show_message("CHECKPOINT UNAVAILABLE / DIFFERENT SORTIE")
		return
	saved.voyage.escort_damage = campaign.voyage.escort_damage
	saved.voyage.wanted = campaign.voyage.wanted
	saved.voyage.warrants = campaign.voyage.warrants.duplicate()
	saved.voyage.standing.assign(campaign.voyage.standing)
	saved.credits = campaign.credits
	saved.spent = campaign.spent
	saved.break_combo()
	if store.save_game(saved) != OK:
		hud.show_message("CHECKPOINT UNAVAILABLE / " + store.message)

func _load_phase(fresh_encounter := false) -> void:
	mode = Mode.TRANSITION
	is_campaign = true
	sequence = ""
	docked = false
	_set_pointer(false)
	if fresh_encounter:
		var departing := campaign
		await _shade_passage(true)
		_close_overlay()
		if mode != Mode.TRANSITION or campaign != departing or not is_campaign:
			passage_veil.color.a = 0
			return
	else:
		var destination := SectorCatalog.name_for(campaign.sector) if campaign.voyage.run.is_empty() else Atlas.name_for(campaign.voyage.system_id)
		hud.show_notice("ENTERING " + campaign.phase.replace("_", " ").to_upper(), destination.to_upper() + " / CHECKPOINT SAVED", [])
		await get_tree().process_frame
	var dock: StationHangar
	if campaign.voyage.run in ["mining", "skirmish"]:
		# Retain one port with the arena. Constructing its cranes, traffic
		# and service deck on the final hit would stall the explosion.
		if _at_current_port():
			dock = station
			dock.reparent(self)
		else:
			dock = _port_hangar()
			add_child(dock)
		dock.set_docked_view(false)
		dock.hide()
	_clear_stage()
	director = FlightDirector.new()
	if fresh_encounter:
		passage = EncounterTransit.new(EncounterTransit.entry_leg(campaign), campaign, settings.reduced_effects)
		passage.prepare_entry(director, dock)
	_enter_phase(false, dock)

func _enter_phase(continuous: bool, local_port: StationHangar = null) -> void:
	checkpoint_elapsed = 0
	hud.fork_notice = ""
	hud.release_fire_hint = false
	orbit_story_beat = 0
	surface_events.reset()
	_set_canopy_shade(0.0)
	credit_hoops.clear()
	if campaign.phase == "launch":
		_prepare_launch()
		return
	hud.campaign = campaign
	var previous_camera: Transform3D = camera.global_transform
	var previous_flight: FlightState = flight
	var entry: Transform3D = director.frame
	var old_offset: Vector2 = flight.offset if continuous else Vector2.ZERO
	var canyon_distance: float = flight.distance if continuous else FlightState.GROUND_DISTANCE
	flight = FlightState.new()
	flight.configure_campaign(campaign)
	flight.frost_slowdown = not (not automation.is_empty() and automation_frost_damage_only)
	if continuous:
		flight.inherit_evasion(previous_flight)
		flight.countermeasure_cooldown = previous_flight.countermeasure_cooldown
		flight.frost_remaining = previous_flight.frost_remaining
		flight.radar_static_remaining = previous_flight.radar_static_remaining
	flight.zero_heat = zero_heat
	flight.offset = old_offset
	_set_cockpit(campaign.ship, campaign.primary_level)
	flight.duration = FlightDirector.ASTEROID_DURATION if campaign.phase == "asteroids" else FlightState.ASSAULT_DURATION
	if campaign.phase.ends_with("_boss") or campaign.phase == "orbit":
		flight.duration = INF
	if campaign.voyage.run == "mining":
		flight.duration = MissionWorld.MINING_DISTANCE / FlightDirector.ASTEROID_SPEED
		flight.distance = campaign.voyage.belt_distance
		flight.elapsed = flight.distance / FlightDirector.ASTEROID_SPEED
	if campaign.phase == "ground_boss":
		flight.distance = canyon_distance
	director.begin_phase(campaign.phase, entry, flight.distance)
	if campaign.voyage.run == "mining":
		director.frame = director.origin * FlightDirector.asteroid_frame(flight.distance)
	hud.flight = flight
	hud.boss_fraction = -1.0
	_apply_settings()
	_set_ground_environment(campaign.phase.begins_with("ground"))
	if campaign.phase == "ground":
		if not launch_prepared:
			_build_world(false)
		launch_prepared = false
	elif campaign.phase == "ground_boss":
		falling_ice.clear()
		for gate in laser_gates:
			gate.queue_free()
		laser_gates.clear()
		for target in targets:
			if target is GroundTurret:
				if target.get_parent() == world:
					continue # Keep its damage and firing clock across the ground/boss boundary.
				turrets.erase(target)
			target.collision_layer = 0
			target.queue_free()
		targets.clear()
		towers.clear()
		_clear_missiles()
		if world == null:
			world = Node3D.new()
			add_child(world)
			if campaign.sector == "thalassa":
				_create_ocean()
				ground_horizon = FrontierArt.horizon(campaign.sector)
				world.add_child(ground_horizon)
				_bind_ocean(ground_horizon)
			next_ground_chunk = floorf(canyon_distance / VectorArt.CHUNK_LENGTH) * VectorArt.CHUNK_LENGTH - VectorArt.CHUNK_LENGTH
			next_road_turret = maxi(0, ceili((canyon_distance - ROAD_TURRET_START) / ROAD_TURRET_SPACING))
		_stream_ground(canyon_distance)
		boss = BossEncounter.new()
		boss.sector = campaign.sector
		boss.health_scale = campaign.health_multiplier()
		world.add_child(boss)
		boss.ocean_age = ocean_age
		boss.configure_pursuit(entry, canyon_distance, director.ground_course)
		targets.assign(boss.parts)
		targets.append_array(turrets)
		_stream_road_turrets(canyon_distance)
	elif campaign.phase == "docking":
		_prepare_station()
		_begin_sequence("station_approach")
		return
	else:
		var scene: MissionWorld
		if continuous and ((campaign.phase == "asteroids" and approaching_belt != null) or (campaign.phase == "orbit_boss" and approaching_boss != null)):
			if campaign.phase == "orbit_boss":
				scene = approaching_boss
				approaching_boss = null
			else:
				scene = approaching_belt
				approaching_belt = null
			var previous_world: Node3D = world
			world = null
			_clear_stage(campaign.phase == "orbit_boss")
			retired_world = previous_world
		else:
			if continuous:
				_clear_stage()
			scene = MissionWorld.new()
			scene.health_scale = campaign.health_multiplier()
			if campaign.voyage.enabled and (campaign.phase == "orbit" or campaign.voyage.run == "mining"):
				scene.defeated = campaign.voyage.defeated
			if campaign.line_run() and campaign.phase == "orbit":
				var line := campaign.voyage.sunday.jo
				scene.encounter = "defense"
				scene.callsign = "JO SAYER / KITCHEN LAUNCH"
				scene.wave_limit = (0 if line.watches % 3 != 2 else 2) if line.watch else 2
			elif campaign.voyage.run == "skirmish":
				scene.encounter = campaign.voyage.encounter
				scene.callsign = campaign.voyage.callsign
				scene.scanner = campaign.voyage.scanner
				scene.wave_limit = campaign.voyage.waves()
				scene.pursuit = campaign.voyage.pursuit_force()
				if scene.pursuit != null:
					scene.health_scale *= scene.pursuit.armor_scale
			elif campaign.voyage.run == "mining":
				scene.mining = true
				scene.mining_seed = campaign.voyage.system_id
			add_child(scene)
			scene.missile_requested.connect(_launch_missile)
			scene.sweep_requested.connect(_start_thermal_sweep)
			scene.build(campaign.phase, director.origin, campaign.sector)
		world = scene
		mission_world = scene
		if local_port != null:
			local_port.reparent(scene)
			scene.local_port = local_port
		scene.encounter_notice.connect(hud.show_message)
		scene.sound_requested.connect(sound.play_cue)
		scene.laser_requested.connect(_fire_enemy_laser)
		scene.rock_shattered.connect(func(rock: Asteroid) -> void:
			_spawn_breakup(rock, true)
			sound.play_destruction(ImpactSpray.Surface.STONE)
			if not rock.fragment: _spawn_rock_fragments(rock))
		targets = scene.targets
		boss = scene.boss
	if boss != null:
		boss.missile_requested.connect(_launch_missile.bind(boss))
	var titles: Dictionary = {"ground": "GROUND ASSAULT / " + SectorCatalog.name_for(campaign.sector).to_upper(), "ground_boss": SectorCatalog.GROUND_BOSSES[campaign.sector].to_upper() + " / PURSUIT", "orbit": "ORBITAL DOGFIGHT / CLEAR ALL HOSTILES", "orbit_boss": SectorCatalog.ORBITAL_BOSSES[campaign.sector].to_upper() + " / PURSUIT", "asteroids": "ASTEROID ESCAPE / COLLISION ALERTS"}
	hud.phase_title = titles[campaign.phase]
	if not campaign.voyage.run.is_empty():
		hud.phase_title = "%s / %s" % [Atlas.name_for(campaign.voyage.system_id).to_upper(), "MINING BELT" if campaign.voyage.run == "mining" else _space_threat()]
	if campaign.phase == "asteroids" and campaign.sector == "xylo":
		hud.phase_title = "HIVE FLEET / EGG-SHIP SURVIVAL"
	hud.objective = "GOLD: MINE / CYAN: COLLECT / VIOLET: VOLATILE / RUST: EVADE" if campaign.phase == "asteroids" else "WEB NODES: SHOOT OR DODGE / RED RADAR: HOSTILES" if campaign.phase == "orbit" else "RADARS JAM TURRETS / AIM HIGH TO SHEAR A TOWER"
	if campaign.phase == "asteroids" and campaign.sector == "xylo":
		hud.objective = "DODGE EGG SHIPS / GOLD CARGO / GUARDIANS RETALIATE IF ATTACKED"
	elif campaign.phase == "orbit":
		hud.objective = MissionWorld.DOGFIGHT_BRIEFS[campaign.sector]
	display_ship.hide()
	if not continuous:
		cursor = get_viewport().get_visible_rect().size * 0.5
	# During continuous flight the trigger belongs to the pilot. A menu click
	# that loads a checkpoint still needs a release before the first shot.
	fire_armed = continuous
	_update_camera()
	if continuous:
		largest_phase_jump = maxf(largest_phase_jump, previous_camera.origin.distance_to(camera.global_position))
		largest_phase_turn = maxf(largest_phase_turn, previous_camera.basis.get_rotation_quaternion().angle_to(camera.global_basis.get_rotation_quaternion()))
	phase_log.append(campaign.phase)
	print("PHASE_ENTERED ", campaign.phase)
	mode = Mode.FLIGHT
	resume_mode = Mode.FLIGHT
	hud.in_transit = false
	sequence = ""
	hud.show_menu("flight", settings)
	_set_pointer(true, not continuous)
	sound.stop_all()
	sound.pause_sounds(false)
	computer_voice.pause_speech(false)
	if campaign.phase.ends_with("_boss"):
		boss.special_hit.connect(_boss_special_hit)
		_voice_event("recon_" + campaign.sector + ("_orbit" if boss.orbital else "_ground"))
		if not campaign.flying_relief() and not automated_session and automation.is_empty():
			computer_voice.start_boss_radio(campaign.sector, boss.orbital)
	elif campaign.flying_relief():
		if campaign.phase == "ground":
			var route := campaign.voyage.sunday
			var title := "SUNDAY LINE" if route.jo != null else "OWN ACCOUNT" if route.sol != null else "NIGHT LINE" if route.timing() else "KITCHEN RELIEF"
			hud.phase_title = title + " / " + SectorCatalog.name_for(campaign.sector).to_upper()
			hud.story_speaker = "JO" if route.jo != null else "SOL" if route.sol != null else "NELL" if route.timing() else "RILL"
			hud.story_caption = route.instruction(campaign.voyage)
			hud.story_seconds = 5.
		elif campaign.timing_run() and campaign.phase == "asteroids":
			hud.story_speaker = "ILEX-7"
			hud.story_caption = "They've started the public clock. Mine's been running since you left."
			hud.story_seconds = 5.5
	elif campaign.phase == "ground" and not continuous and automation.is_empty() and not automated_session and not campaign.voyage.enabled:
		computer_voice.say_arrival(campaign.sky_quarter, campaign.headlight)
	elif campaign.phase == "ground" and campaign.sector in ["ignis", "vespera", "xylo"]:
		_voice_event(campaign.sector + "_arrival")
	elif campaign.phase == "asteroids" and campaign.sector == "xylo":
		_voice_event("xylo_hive")
	if campaign.line_run() and campaign.phase == "orbit":
		rescue_convoy = mission_world.convoy
		line_escort = SundayEscort.new()
		mission_world.add_child(line_escort)
		line_escort.radio.connect(_line_radio)
		line_escort.notice.connect(hud.show_message)
		line_escort.breakup.connect(_spawn_burst)
		line_escort.setup(campaign, mission_world, director.frame)
		hud.phase_title = "SUNDAY LINE / " + SectorCatalog.name_for(campaign.sector).to_upper()
		var line := campaign.voyage.sunday.jo
		if line.phase == SundayLine.Phase.RESCUE:
			_line_radio(26)
		elif not line.watch and campaign.sector != "cryo":
			_line_radio(SundayLine.CALLS[campaign.sector][0])
	elif campaign.voyage.encounter == "defense":
		rescue_convoy = mission_world.convoy
		rescue_convoy.apply_damage(campaign.voyage.defense_damage)
	elif campaign.voyage.encounter == "trader" and mission_world.orbit_cleared():
		_release_freight(camera.global_transform * Vector3(0, 0, -74))
	if mission_world != null and (mission_world.mining or not mission_world.encounter.is_empty()):
		_update_space_objective()
	if boss != null:
		hud.objective = boss.objective()
	if campaign.first_rescue():
		if (campaign.phase == "orbit_boss" and campaign.sector in RescueConvoy.ORBIT_SECTORS) or (campaign.phase == "asteroids" and campaign.sector == "xylo"):
			rescue_convoy = mission_world.ensure_convoy()
			rescue_convoy.apply_damage(campaign.voyage.escort_damage)
			sound.play_cue("radar_ping")
			rescue_convoy.advance(0, director.frame, false)
		if campaign.sector == "ignis" and campaign.phase == "orbit":
			_boarding_cue("ignis_orbit")
		if campaign.sector == "xylo" and campaign.phase == "asteroids":
			for target in targets:
				if target is EggShip and target.infested: target.mark_brood()
			hud.objective = "GUIDE THE CLINIC BOAT / SPARE RED BROOD / RAIDERS ARE HOSTILE"
			if not campaign.escort_lost():
				_boarding_cue("xylo_landmark")
	if campaign.escort_lost():
		hud.phase_title = "ESCORT LOST / SURVIVE TO RETRY"
	elif passage == null and is_instance_valid(rescue_convoy) and not rescue_convoy.destroyed and campaign.voyage.enabled:
		hud.show_message("PROTECT THE ESCORT / AMBER SIGHT MEANS HOLD FIRE")
	if passage != null:
		_begin_passage()
	if not automated_session and automation.is_empty() and DisplayServer.get_name() != "headless" and not get_window().has_focus():
		pause_flight()
	if not automation.is_empty() and not screenshot_directory.is_empty():
		await get_tree().process_frame
		await _capture("phase-" + campaign.phase + ".png")

func _finish_phase() -> void:
	if not is_campaign or passage != null or campaign.phase == "market":
		return
	var previous_phase: String = campaign.phase
	print("PHASE_FINISHED ", previous_phase, " active_seconds=", flight.elapsed)
	var next: CampaignState = _snapshot()
	if next.voyage.run in ["mining", "skirmish"]:
		var departure := EncounterTransit.new(EncounterTransit.RETURN, next, settings.reduced_effects)
		next.voyage.finish_run(next)
		if not _save_campaign(next, _finish_phase):
			return
		_disarm_primary()
		passage = departure
		_begin_passage()
		return
	next.voyage.reset_encounter()
	if previous_phase == "orbit" and next.line_run():
		next.phase = "docking"
		next.shields = next.shield_capacity()
		if not _save_campaign(next, _finish_phase):
			return
		_disarm_primary()
		_enter_phase(true)
		return
	var index: int = CampaignState.PHASES.find(previous_phase)
	if previous_phase == "orbit_boss" and next.timing_run():
		next.voyage.sunday.nell.cleared(next.voyage.board.elapsed)
	next.phase = CampaignState.PHASES[index + 1]
	var escorted := not next.escort_lost()
	if previous_phase == "asteroids" and escorted and next.first_rescue() and next.sector == "xylo" and next.rescue_method != "detour":
		next.rescue_method = "brood_passage"
	next.shields = next.shield_capacity()
	if not _save_campaign(next, _finish_phase):
		return
	_disarm_primary()
	match previous_phase:
		"ground": _enter_phase(true)
		"ground_boss": _begin_sequence("ground_victory")
		"orbit": _begin_sequence("blockade_exit")
		"orbit_boss":
			_begin_sequence("orbital_victory")
			if campaign.sector == "vespera" and not campaign.vespera_boarding.is_empty(): victory_reply = "last_car"
			elif escorted and campaign.first_rescue():
				var endings := {"cryo":"cryo_manifest", "ignis":"ignis_cooled", "thalassa":"thalassa_out"}
				victory_reply = endings.get(campaign.sector, "")
		"asteroids":
			_begin_sequence("belt_exit")
			if escorted and campaign.sector == "xylo" and campaign.first_rescue(): _boarding_cue("xylo_passed")

func _shade_passage(cover: bool) -> void:
	# The previous screen stays visible during the fade. Its station tabs
	# and save-retry actions must stop accepting input immediately.
	passage_veil.mouse_filter = Control.MOUSE_FILTER_STOP
	var tween := passage_veil.create_tween()
	tween.tween_property(passage_veil, "color:a", 1.0 if cover else 0.0, 0.24).set_trans(Tween.TRANS_SINE)
	await tween.finished
	passage_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE

func _begin_port_arrival(planets: bool) -> void:
	hud.reset_station()
	# Peaceful jumps and orbital transfers have no combat world to coast
	# through. Their destination has already been paid for and saved.
	_clear_stage()
	docked = false
	director = FlightDirector.new()
	flight = FlightState.new()
	flight.configure_campaign(campaign)
	hud.flight = flight
	_set_cockpit(campaign.ship, campaign.primary_level)
	_set_ground_environment(false)
	mission_world = MissionWorld.new()
	world = mission_world
	add_child(world)
	mission_world.local_port = _port_hangar()
	world.add_child(mission_world.local_port)
	passage = EncounterTransit.new(EncounterTransit.RETURN, campaign, settings.reduced_effects)
	passage.return_to_planets = planets
	_begin_passage()

func _begin_passage() -> void:
	passage.begin(director, mission_world, flight.speed)
	sequence = passage.kind
	sequence_log.append(sequence)
	sequence_time = 0.0
	mode = Mode.TRANSITION
	fire_armed = false
	_set_pointer(true)
	hud.show_menu("flight", settings)
	hud.passage = passage
	hud.in_transit = true
	hud.release_fire_hint = false
	hud.contacts.clear()
	hud.incoming.clear()
	hud.radar_contacts.clear()
	hud.hostile_bearing = Vector2.ZERO
	hud.tractor_active = false
	hud.web_warning = false
	hud.guide_radius = 0
	hud.phase_title = passage.system + " / " + {EncounterTransit.LAUNCH: "DEPARTURE",
		EncounterTransit.NAVAL: "STATION ESCORT" if passage.tender != null else "COMBAT PATROL",
		EncounterTransit.CONTACT: "APPROACH", EncounterTransit.RETURN: "RETURN TO PORT"}[sequence]
	if sequence == EncounterTransit.RETURN:
		for web in mission_world.webs:
			web.disarm()
		for pickup in mineral_pickups:
			pickup.lifetime = minf(pickup.lifetime, pickup.age + 1.5)
	else:
		flight.speed = 126.0 if sequence == EncounterTransit.CONTACT else 0.0
	_update_camera()
	_passage_instruments(-1.0)

func _passage_instruments(previous: float) -> void:
	sequence_time = passage.clock
	var remaining := passage.duration - sequence_time
	hud.boss_fraction = sequence_time / passage.duration
	hud.transit_seconds = ceili(remaining)
	hud.objective = passage.objective()
	passage.fly_formation(director.frame, flight.speed)
	passage.update_stars(_flight_view().global_transform, maxf(0, sequence_time - maxf(previous, 0)), flight.speed)
	if passage.kind != EncounterTransit.RETURN and sequence_time >= (0.52 if passage.kind == EncounterTransit.CONTACT else 2.1):
		hud.sensors.scan_approach(camera, targets)
		hud.radar_contacts = hud.sensors.returns
	passage_veil.color.a = 1.0 - smoothstep(0, 0.42, remaining if sequence == EncounterTransit.RETURN else sequence_time)
	for at: float in passage.cues:
		if previous < at and sequence_time >= at:
			var cue: Variant = passage.cues[at]
			if cue is AudioStream:
				sound.play_sound(cue)
			else:
				sound.play_cue(cue)
	if previous < passage.radio_at and sequence_time >= passage.radio_at:
		passage.caption = computer_voice.approach_call(passage.radio)

func _advance_passage(delta: float) -> void:
	if passage.skip_requested:
		_finish_passage()
		return
	var previous := director.frame.origin
	var before := passage.clock
	passage.fly(director, delta)
	var step := passage.clock - before
	flight.speed = director.frame.origin.distance_to(previous) / maxf(0.000001, step)
	if passage.terminal != null:
		passage.terminal.advance(step)
	mission_world.coast(step, director.frame)
	if sequence == EncounterTransit.RETURN:
		# The checkpoint is already in port. Let the final explosion and
		# ordnance play out without resolving more hits, drops or penalties.
		var recenter := flight.advance_evasion(step)
		flight.offset *= exp(-recenter * 2.2)
		flight.offset_velocity *= exp(-step * 6.0)
		flight.damage_flash = maxf(0.0, flight.damage_flash - step)
		flight.hit_flash = maxf(0.0, flight.hit_flash - step)
		flight.advance_primary(step, false)
		_advance_rotors(step, false)
		_advance_rock_fragments(step, previous, director.frame.origin)
		for pickup in mineral_pickups:
			pickup.advance(step, previous, director.frame.origin, false, false)
		_advance_debris(step)
		_advance_missiles(step, previous, director.frame.origin, false)
		_advance_torpedoes(step, false)
		_advance_plasma(step)
		_advance_explosions(step)
		_update_beams(step)
		_set_sky_planet_visibility(1.0 - smoothstep(EncounterTransit.BRAKE, passage.duration, passage.clock))
	_update_camera()
	_passage_instruments(before)
	if passage.clock >= passage.duration - 0.000001:
		_finish_passage()

func _finish_passage() -> void:
	var leg := passage
	_end_passage()
	if leg.skip_requested:
		sound.stop_all()
	if leg.kind == EncounterTransit.RETURN:
		# Hand the same moving hangar to the port. Do not call story docking,
		# which grants different repairs and settles the rescue campaign.
		var arrival := Node3D.new()
		add_child(arrival)
		leg.terminal.reparent(arrival)
		_clear_stage()
		world = arrival
		station = leg.terminal
		# Rebase under the fade. Repeated sorties should start at the
		# same berth, regardless of the pilot's last heading in combat.
		station.transform = DOCK_POSE
		director.frame = DOCK_POSE * Transform3D(Basis(Vector3.UP, PI), EncounterTransit.BERTH)
		flight.offset = Vector2.ZERO
		flight.speed = 0
		hud.station_tab = "sector"
		_show_market()
		if leg.return_to_planets:
			hud.port_console.open("system")
		sound.play_cue("docking_latch")
		if not leg.skip_requested:
			passage_veil.color.a = 1.0
			_shade_passage(false)
		return
	director.frame = director.transition_end
	flight.speed = leg.entry_speed
	if leg.terminal != null:
		leg.terminal.hide()
		leg.terminal.set_docked_view(false)
	if leg.streaks != null:
		leg.streaks.queue_free()
	hud.phase_title = "%s / %s" % [leg.system, "MINING BELT" if leg.mining else _space_threat()]
	_update_space_objective()
	fire_armed = false
	mode = Mode.FLIGHT
	resume_mode = Mode.FLIGHT
	cursor = get_viewport().get_visible_rect().size * 0.5
	hud.cursor = cursor
	_set_pointer(true, true)
	_update_camera()
	leg.clock = leg.duration
	leg.fly_formation(director.frame, flight.speed)
	if leg.tender != null:
		hud.show_message("PROTECT THE ESCORT / AMBER SIGHT MEANS HOLD FIRE")
	_update_contacts()

func _end_passage() -> void:
	if passage == null:
		return
	computer_voice.cancel_group("approach")
	passage = null
	hud.passage = null
	sequence = ""
	hud.in_transit = false
	hud.boss_fraction = -1.0
	passage_veil.color.a = 0

func _begin_sequence(kind: String) -> void:
	hud.fork_notice = ""
	hud.release_fire_hint = false
	credit_hoops.clear()
	if kind == "planet_descent" and not campaign.flying_relief() and not campaign.voyage.enabled and automation.is_empty() and not automated_session:
		computer_voice.say_arrival(campaign.sky_quarter, campaign.headlight)
	_disarm_primary()
	sequence = kind
	sequence_time = 0.0
	var duration: float = TRANSIT_LEGS[kind]
	transit_time_at_leg_start = duration
	var leg := kind
	while NEXT_LEG.has(leg):
		leg = NEXT_LEG[leg]
		transit_time_at_leg_start += TRANSIT_LEGS[leg]
	hud.transit_seconds = ceili(transit_time_at_leg_start)
	mode = Mode.TRANSITION
	hud.in_transit = true
	hud.boss_fraction = -1.0
	hud.show_menu("flight", settings)
	hud.phase_title = kind.replace("_", " ").to_upper()
	hud.objective = "FLIGHT COMPUTER / AUTOMATIC TRANSIT"
	sequence_log.append(kind)
	if kind == "ground_victory":
		# The confirmation whistle shares the voice band. Let the
		# commander finish before the cockpit acknowledges the kill.
		victory_reply = kind
	else:
		sound.play_cue(kind)
	print("FLIGHT_SEQUENCE ", kind)
	var end: Transform3D = director.frame
	match kind:
		"station_departure":
			end = station.global_transform * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, 180))
			director.begin_transition(end, duration, 0, 36)
			hud.objective = "UNDOCKING / " + station.architecture.title
		"warp_alignment":
			director.begin_transition(launch_approach.alignment_frame, duration, 36, 180, false)
			hud.objective = "CLEARING STATION / HYPERDRIVE CHARGING"
		"hyperspace":
			director.begin_transition(launch_approach.descent_frame, duration, 180, 180, false)
			hud.objective = "HYPERSPACE / " + SectorCatalog.name_for(campaign.sector).to_upper() + " INBOUND"
		"planet_descent":
			end = director.ground_course * FlightState.rail_frame(0)
			director.begin_transition(end, duration, 180, FlightState.SPEED)
			hud.objective = "ATMOSPHERIC DESCENT / CANYON APPROACH"
		"ground_victory":
			end = director.ground_course * FlightState.rail_frame(flight.distance + FlightState.SPEED * duration)
			director.begin_transition(end, duration, FlightState.SPEED, FlightState.SPEED)
			hud.objective = "KEEPING PACE / CONFIRMING DESTRUCTION"
		"orbital_victory":
			end.origin -= end.basis.z * FlightState.SPEED * duration
			director.begin_transition(end, duration, FlightState.SPEED, FlightState.SPEED)
			hud.objective = "REACTOR CASCADE / CLEARING THE WRECKAGE"
			_prepare_belt(end)
		"ascent":
			end.origin += -end.basis.z * 620.0 + Vector3.UP * 560.0
			director.begin_transition(end, duration, flight.speed, FlightDirector.DOGFIGHT_SPEED)
			hud.objective = "CLIMBING THROUGH THE ATMOSPHERE / ORBIT AHEAD"
		"blockade_exit":
			mission_world.pending_webs = 0
			for web in mission_world.webs:
				web.disarm()
			hud.web_warning = false
			for target in targets:
				if target is EnemyFighter and not target.destroyed:
					target.spawn_position = target.global_position
					target.age = 0
					target.motion_age = 0
					target.drive_clock = 0
					target.sector_tactic = false
					target.velocity = -director.frame.basis.z * 90.0
					target.lifetime = 5.0
			end = FlightDirector.orbital_boss_entry(director.frame)
			approaching_boss = MissionWorld.new()
			approaching_boss.health_scale = campaign.health_multiplier()
			add_child(approaching_boss)
			approaching_boss.missile_requested.connect(_launch_missile)
			approaching_boss.sweep_requested.connect(_start_thermal_sweep)
			approaching_boss.build("orbit_boss", end, campaign.sector)
			if campaign.first_rescue() and campaign.sector in RescueConvoy.ORBIT_SECTORS:
				approaching_boss.ensure_convoy().join_formation(end, duration)
			director.begin_transition(end, duration, FlightDirector.DOGFIGHT_SPEED, FlightState.SPEED, false)
			hud.objective = "CAPITAL SHIP DETECTED / TURNING ONTO INTERCEPT COURSE"
		"belt_transfer":
			director.begin_transition(belt_entry, duration, FlightState.SPEED, FlightDirector.ASTEROID_SPEED)
			hud.objective = "PULLING UP INTO THE HIVE FLEET / SAFE CORRIDOR" if campaign.sector == "xylo" else "PULLING UP INTO THE BELT / COMPUTING A SAFE CORRIDOR"
		"belt_exit":
			for pirate in mission_world.pirates:
				pirate.retire()
			_clear_salvage()
			_clear_torpedoes()
			_prepare_station(true)
			hud.objective = "CLEARING THE LAST EGG SHIPS / PORT BEACON ACQUIRED" if campaign.sector == "xylo" else "CLEARING THE LAST ROCKS / PORT BEACON ACQUIRED"
		"belt_climb":
			end = station.global_transform * Transform3D(Basis.IDENTITY, Vector3(0, 0, 430))
			director.begin_transition(end, duration, FlightDirector.ASTEROID_SPEED, FlightDirector.ASTEROID_SPEED)
			hud.objective = "PULLING UP / " + station.architecture.title + " AHEAD"
		"station_approach":
			end = station.global_transform * Transform3D(Basis.IDENTITY, Vector3(0, 0, 85))
			director.begin_transition(end, duration, FlightDirector.ASTEROID_SPEED, 9.0)
			hud.objective = "DOCKING CLEARANCE RECEIVED / ALIGNING WITH BAY"
		"docking":
			end = station.global_transform * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -12))
			director.begin_transition(end, duration, 9.0, 0.0, false)
			hud.objective = "AUTODOCK ENGAGED / TURNING INTO THE DEPARTURE BERTH"

func _advance_sequence(delta: float) -> void:
	if passage != null:
		_advance_passage(delta)
		return
	var duration: float = TRANSIT_LEGS[sequence]
	var carry: float = maxf(0.0, sequence_time + delta - duration)
	# Land exactly on the endpoint even when fixed ticks sum just short of it.
	if sequence_time + delta >= duration - 0.0000001:
		delta = duration - sequence_time
	if not parasites.is_empty():
		_advance_parasites(delta)
		if flight.hull <= 0:
			sequence = ""
			_eject.call_deferred()
			return
	sequence_time += delta
	hud.transit_seconds = ceili(snappedf(transit_time_at_leg_start - sequence_time, 0.0000001))
	if station is StationHangar:
		station.advance(delta)
	flight.advance_primary(delta, false)
	flight.frost_remaining = maxf(0, flight.frost_remaining - delta)
	flight.radar_static_remaining = maxf(0, flight.radar_static_remaining - delta)
	if flight.frost_remaining < 0.000001:
		flight.frost_remaining = 0.0
	flight.countermeasure_cooldown = maxf(0, flight.countermeasure_cooldown - delta)
	var recenter_time: float = flight.advance_evasion(delta)
	var previous: Vector3 = director.frame.origin
	var previous_transition_time: float = director.transition_time
	var finished: bool
	if sequence == "ground_victory":
		flight.distance += FlightState.SPEED * delta
		director.frame = director.ground_course * FlightState.rail_frame(flight.distance)
		finished = sequence_time >= duration
	elif sequence == "belt_exit":
		flight.distance += FlightDirector.ASTEROID_SPEED * delta
		director.frame = director.origin * FlightDirector.asteroid_frame(flight.distance)
		finished = sequence_time >= duration
	else:
		finished = director.advance_transition(delta)
	flight.speed = director.frame.origin.distance_to(previous) / delta
	hud.boss_fraction = sequence_time / duration
	flight.offset.x = lerpf(flight.offset.x, 0.0, 1.0 - exp(-recenter_time * 1.5))
	flight.offset.y = lerpf(flight.offset.y, 0.0, 1.0 - exp(-delta * 1.5))
	if sequence == "ascent":
		var fraction: float = sequence_time / FlightDirector.ASCENT_DURATION
		_set_sky_planet_visibility(smoothstep(0.15, 0.9, fraction))
		for child in get_children():
			if child is WorldEnvironment:
				var air := 1.0 - smoothstep(0.0, 1.0, fraction)
				_set_daylight(air)
				child.environment.fog_density = _sector_extinction() * air + sin(fraction * PI) * 0.008
				child.environment.sky.sky_material.set_shader_parameter("atmosphere_mix", air)
				child.environment.fog_light_color = _sector_fog().lerp(Color("#05060b"), fraction)
		if fraction > 0.88:
			world.hide()
	if sequence == "docking":
		_set_sky_planet_visibility(1.0 - smoothstep(0, FlightDirector.DOCK_DURATION, sequence_time))
	if sequence == "ground_victory":
		_stream_ground(flight.distance)
	if sequence in ["ground_victory", "ascent"]:
		_advance_ocean(delta)
		if xylo_rovers != null:
			xylo_rovers.advance(delta)
		for field in xylo_fields:
			field.advance(delta, director.frame.origin, director.frame.origin)
		if city_traffic != null:
			city_traffic.advance(delta, flight.distance)
		for vent in heat_vents:
			vent.advance(delta, director.frame.origin, director.frame.origin)
		for frost in frost_fields:
			frost.advance(delta, director.frame.origin, director.frame.origin)
	if mission_world != null and mission_world.phase == "asteroids":
		_advance_rock_fragments(delta, camera.global_position, director.frame.origin)
		mission_world.advance(delta, director.frame)
	if approaching_belt != null:
		approaching_belt.animate_belt(delta, director.frame)
	if approaching_boss != null:
		approaching_boss.boss.advance_visuals(director.transition_time - previous_transition_time)
	if sequence in ["blockade_exit", "orbital_victory", "belt_transfer"]:
		for target in targets:
			if target is EnemyFighter:
				target.advance(delta, director.frame.origin, Vector3.ZERO)
	if boss != null:
		boss.ocean_age = ocean_age
		boss.advance(delta, director.frame.origin, (director.frame.origin - previous) / delta)
		# The wreck and radio both need time to fall silent before the
		# rescued crew replies. Both clocks stop during a pause.
		if (not victory_reply.is_empty() and boss.death_time >= VICTORY_ACK_DELAY
				and not computer_voice.death_cry_active() and not computer_voice.critical_warning_active()):
			if victory_reply == "ground_victory":
				sound.play_cue(victory_reply)
			else:
				_boarding_cue(victory_reply)
			victory_reply = ""
	_advance_missiles(delta, previous, director.frame.origin, false)
	_advance_debris(delta)
	_advance_explosions(delta)
	_update_beams(delta)
	_advance_torpedoes(delta, false)
	_advance_plasma(delta)
	for tower in towers:
		tower.advance(delta)
	_update_camera()
	if launch_approach != null:
		_advance_ocean(delta)
		if xylo_rovers != null:
			xylo_rovers.advance(delta)
		if city_traffic != null:
			city_traffic.advance(delta, 0)
		var destination_mix: float = 1.0 if campaign.sector == "cryo" else 0.0
		var destination_city: float = 1.0 if campaign.sector == "vespera" else 0.0
		var destination_swamp: float = 1.0 if campaign.sector == "xylo" else 0.0
		var destination_ocean: float = 1.0 if campaign.sector == "thalassa" else 0.0
		var destination_desert: float = 1.0 if campaign.sector == "kharon" else 0.0
		if sequence == "hyperspace":
			var progress: float = smoothstep(0, LaunchApproach.HYPERSPACE_DURATION, sequence_time)
			_set_sky_mix(lerpf(launch_sky_start, destination_mix, progress), lerpf(launch_city_start, destination_city, progress), lerpf(launch_swamp_start, destination_swamp, progress), lerpf(launch_ocean_start, destination_ocean, progress), lerpf(launch_desert_start, destination_desert, progress))
		elif sequence == "planet_descent":
			_set_sky_mix(destination_mix, destination_city, destination_swamp, destination_ocean, destination_desert)
		var intensity: float = sin(clampf(sequence_time / LaunchApproach.HYPERSPACE_DURATION, 0, 1) * PI) if sequence == "hyperspace" else 0.0
		var descent: float = clampf(sequence_time / FlightDirector.DESCENT_DURATION, 0, 1) if sequence == "planet_descent" else 0.0
		var planet_reveal: float = smoothstep(0, 2.4, sequence_time) if sequence == "planet_descent" else 0.0
		var ground_reveal: float = launch_approach.terrain_reveal(camera.global_transform) if sequence == "planet_descent" else 0.0
		launch_approach.advance(delta, intensity, planet_reveal, ground_reveal, camera.global_transform)
		if sequence == "planet_descent":
			if ground_reveal == 1.0 and launch_approach.curvature == 0.0:
				launch_approach.restore_ground()
			camera.far = lerpf(LaunchApproach.VIEW_DISTANCE, VectorArt.VIEW_DISTANCE, smoothstep(0.1, 0.85, descent))
			for child in get_children():
				if child is WorldEnvironment:
					child.environment.fog_enabled = true
					# Crossfade at the physical shell instead of fogging the globe from orbit.
					var air: float = launch_approach.local_air
					_set_daylight(air)
					child.environment.sky.sky_material.set_shader_parameter("atmosphere_mix", air)
					child.environment.fog_density = _sector_extinction() * air * air
					child.environment.fog_light_color = _sector_fog()
	hud.contacts.clear()
	hud.radar_contacts.clear()
	hud.incoming.clear()
	if finished:
		var ended: String = sequence
		sequence = ""
		if NEXT_LEG.has(ended):
			_begin_sequence(NEXT_LEG[ended])
			if carry > 0.0000001:
				_advance_sequence(carry)
			return
		match ended:
			"planet_descent": _finish_launch()
			"ascent", "blockade_exit", "belt_transfer": _enter_phase(true)
			"docking": _complete_docking()

func _prepare_launch(reuse_station: bool = false) -> void:
	hud.reset_station()
	launch_sky_start = sky_icy_mix
	launch_city_start = sky_city_mix
	launch_swamp_start = sky_swamp_mix
	launch_ocean_start = sky_ocean_mix
	launch_desert_start = sky_desert_mix
	var departure_world: Node3D
	var departure_station: Node3D
	var start: Transform3D
	if reuse_station and is_instance_valid(station):
		departure_world = world
		departure_station = station
		# Keep traffic moving, but vacate our berth before the flight deck
		# comes into sight through the cockpit on the way out.
		if departure_station is StationHangar:
			departure_station.set_docked_view(true)
		start = camera.global_transform
		world = null
		_clear_stage()
	else:
		_clear_stage()
		departure_world = Node3D.new()
		add_child(departure_world)
		departure_station = _port_hangar()
		departure_world.add_child(departure_station)
		departure_station.global_transform = Transform3D(Basis(Vector3.UP, PI), Vector3(0, 2200, 11000))
		start = departure_station.global_transform * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -12))
	director = FlightDirector.new()
	director.frame = start
	flight = FlightState.new()
	flight.configure_campaign(campaign)
	flight.duration = INF
	flight.speed = 0
	flight.zero_heat = zero_heat
	hud.flight = flight
	hud.campaign = campaign
	_set_cockpit(campaign.ship, campaign.primary_level)
	_apply_settings()
	launch_approach = LaunchApproach.new()
	launch_approach.sector = campaign.sector
	add_child(launch_approach)
	launch_approach.configure(departure_station.global_transform)
	director.ground_course = launch_approach.ground_course
	_build_world(false)
	launch_approach.attach_ground(world, ground_horizon, _haze_profile()[0])
	retired_world = departure_world
	station = departure_station
	launch_prepared = true
	camera.far = LaunchApproach.VIEW_DISTANCE
	_set_ground_environment(false, false)
	_set_sky_planet_visibility(0)
	cursor = get_viewport().get_visible_rect().size * 0.5
	fire_armed = false
	display_ship.hide()
	docked = false
	_update_camera()
	_set_pointer(true, true)
	phase_log.append("launch")
	print("PHASE_ENTERED launch")
	sound.stop_all()
	sound.pause_sounds(false)
	_begin_sequence("station_departure")
	computer_voice.pause_speech(false)
	_voice_event("rescue_launch" if campaign.ship == "emergency" else ["primary_pulse", "primary_quad", "primary_tachyon"][campaign.primary_level])

func _finish_launch() -> void:
	var next: CampaignState = _snapshot()
	next.phase = "ground"
	if not _save_campaign(next, _finish_launch):
		return
	launch_approach.restore_ground()
	launch_approach.queue_free()
	launch_approach = null
	station = null
	camera.far = VectorArt.VIEW_DISTANCE
	_enter_phase(true)
	cursor = get_viewport().get_visible_rect().size * 0.5
	_set_pointer(true, true)

func _prepare_belt(clearance_end: Transform3D) -> void:
	var heading := Vector3(-clearance_end.basis.z.x, 0, -clearance_end.basis.z.z).normalized()
	# Anchor the preview to the reveal point, not the end of the timed wreckage coast.
	# The near side of the giant belt can protrude over 250 m before its entry frame.
	belt_entry = Transform3D(Basis.looking_at(heading), director.frame.origin + heading * (VectorArt.VIEW_DISTANCE + 320.0) + Vector3.UP * 550)
	var origin: Transform3D = belt_entry * Transform3D(FlightDirector.asteroid_frame(0).basis.inverse(), Vector3.ZERO)
	approaching_belt = MissionWorld.new()
	approaching_belt.health_scale = campaign.health_multiplier()
	add_child(approaching_belt)
	approaching_belt.missile_requested.connect(_launch_missile)
	approaching_belt.sweep_requested.connect(_start_thermal_sweep)
	var arrival: PackedVector3Array = FlightDirector.transition_path(clearance_end, belt_entry, FlightDirector.BELT_TRANSFER_DURATION, FlightState.SPEED, FlightDirector.ASTEROID_SPEED)
	approaching_belt.build("asteroids", origin, campaign.sector, arrival)

func _prepare_station(preserve_belt: bool = false) -> void:
	var entry: Transform3D = director.frame
	if not preserve_belt:
		_clear_stage()
		world = Node3D.new()
		add_child(world)
	station = _port_hangar()
	world.add_child(station)
	station.global_transform = FlightDirector.asteroid_station(director.origin, flight.distance) if preserve_belt else entry * Transform3D(Basis.IDENTITY, Vector3(0, 0, -500))
	docked = false
	display_ship.hide()
	_set_ground_environment(false)
	phase_log.append("docking")

func _complete_docking() -> void:
	hud.reset_station()
	var next: CampaignState = _snapshot()
	var relief := next.flying_relief()
	var timing := next.timing_run()
	var line := next.line_run()
	var before := next.voyage.sunday.nell.slips.size() if timing else 0
	next.dock(true, automation.is_empty(), flight.hull)
	if not _save_campaign(next, _complete_docking):
		return
	docked = true
	flight.offset = Vector2.ZERO
	flight.speed = 0.0
	hud.station_tab = "hangar" if campaign.tour_result.is_empty() else "market"
	_reset_hangar_overview()
	print("DOCKING_COMPLETE local_position=", station.to_local(camera.global_position))
	_show_market()
	if timing or line:
		_on_station_tab_requested("sunday")
	elif relief:
		_on_station_tab_requested("exchange")
	sound.play_cue("docking_latch")
	if timing and before == 5 and campaign.voyage.sunday.nell.slips.size() == 6 \
			and not automated_session and automation.is_empty() and SundayCinema.enabled():
		await _play_sunday_cinema("B2", true, campaign.ship)
		return
	if not campaign.tour_result.is_empty():
		SynthAudio.play_ui(get_tree(), "tour_complete")
	if mode == Mode.MARKET and not line: _voice_event("docking")

func _eject() -> void:
	credit_hoops.clear()
	if ship_loss != null or campaign.ship.is_empty():
		return
	computer_voice.end_boss_radio()
	interference.cancel()
	_clear_parasites()
	if surface_events.pilot_caught:
		surface_events.reset()
		_set_canopy_shade(0.0)
	sequence = ""
	var lost_ship := campaign.ship
	var lost_primary := campaign.primary_level
	var lost_in_orbit := _vacuum_effects()
	var next: CampaignState = _snapshot()
	next.eject()
	if not _save_campaign(next, _eject):
		return
	hud.reset_station()
	hud.station_tab = "market"
	mode = Mode.TRANSITION
	_set_pointer(false)
	sound.stop_all()
	_clear_beams()
	surface_weather.hide()
	sound.play_cue("ejection")
	_voice_event("ejection")
	hud.hide()
	$CockpitArtworkLayer.hide()
	ship_loss = PlayerDestruction.new()
	ship_loss.orbital = lost_in_orbit
	add_child(ship_loss)
	ship_loss.reactor_burst.connect(func() -> void:
		sound.play_destruction(ImpactSpray.Surface.HULL)
		sound.play_reactor_blast())
	ship_loss.begin(camera.global_transform, lost_ship, lost_primary, settings["reduced_effects"])
	music.set_paused(false)
	music.request_scene(AmbientMusic.SHIP_LOSS)
	if not automation.is_empty():
		await _capture("ejection.png")

func _end_ship_loss() -> void:
	if ship_loss == null:
		return
	camera.make_current()
	ship_loss.queue_free()
	ship_loss = null
	$CockpitArtworkLayer.show()
	hud.show()

func _reset_hangar_overview() -> void:
	hangar_zoom_fov = 75.0
	_select_hangar_camera(0)

func _hangar_controls_active() -> bool:
	return hangar_observation and ((mode == Mode.MARKET and hud.station_tab == "hangar") or (mode == Mode.TITLE and hud.mode == "title"))

func _on_hangar_view_toggled(active: bool) -> void:
	hangar_observation = active and mode in [Mode.TITLE, Mode.MARKET]
	if hangar_observation:
		$CockpitArtworkLayer.hide()
		camera.far = 3800.0 if mode == Mode.TITLE else maxf(VectorArt.VIEW_DISTANCE, 900.0)
		_apply_hangar_camera()
	else:
		camera.far = VectorArt.VIEW_DISTANCE
		camera.fov = 75.0
		$CockpitArtworkLayer.visible = campaign == null or campaign.voyage.work.registered
		if station != null and mode == Mode.MARKET:
			camera.global_transform = station.global_transform * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -12))

func _select_hangar_camera(preset: int) -> void:
	hangar_cam_preset = clampi(preset, 0, 3)
	hangar_look_offset = Vector2.ZERO
	if hangar_observation:
		_apply_hangar_camera()

func _apply_hangar_camera() -> void:
	if station == null:
		return
	camera.fov = hangar_zoom_fov
	if hangar_cam_preset == 1 and station is StationHangar:
		camera.global_transform = (station as StationHangar).get_crane_load_camera_transform(hangar_look_offset)
		return
	var local_eye := Vector3(-23.0, 9.5, -24.0)
	var local_target := Vector3(5.0, -4.0, 118.0)
	match hangar_cam_preset:
		0:
			if mode == Mode.TITLE:
				local_eye = AstraOverview.EYE
				local_target = AstraOverview.TARGET
			else:
				local_eye = Vector3(16, 7, 58)
				local_target = Vector3(-5, -6, -80)
		2:
			local_eye = Vector3(0.0, 4.5, 22.0)
			local_target = Vector3(0.0, -5.0, 195.0)
		3:
			var bay := station as StationHangar
			if bay != null and bay.player_berth_ship != null:
				var berth := bay.berth_camera_transform()
				local_eye = berth.origin
				local_target = local_eye - berth.basis.z
	var world_eye: Vector3 = station.global_transform * local_eye
	var world_target: Vector3 = station.global_transform * local_target
	var base_xform := Transform3D(Basis.IDENTITY, world_eye).looking_at(world_target, station.global_basis.y)
	base_xform.basis = Basis(station.global_basis.y, hangar_look_offset.x) * base_xform.basis
	base_xform.basis = base_xform.basis * Basis(Vector3.RIGHT, hangar_look_offset.y)
	camera.global_transform = base_xform

func _port_hangar() -> StationHangar:
	var v := campaign.voyage
	return StationHangar.new(v.system_id, v.orbit)

func _at_current_port() -> bool:
	var v := campaign.voyage
	return station is StationHangar and station.architecture.address == v.system_id * 10 + v.orbit

func _create_docked_station(preview := true) -> void:
	_clear_stage()
	world = Node3D.new()
	add_child(world)
	station = MissionWorld.station() if preview else _port_hangar()
	station.transform = DOCK_POSE
	world.add_child(station)
	director.frame = station.global_transform * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -12))
	camera.global_transform = director.frame

func _show_market(error: String = "") -> void:
	_clear_parasites()
	computer_voice.pause_speech(false)
	if not error.is_empty():
		hangar_observation = false
	_set_cockpit(campaign.ship, campaign.primary_level)
	if not _at_current_port():
		_create_docked_station(false)
	docked = true
	if station is StationHangar:
		station.set_docked_view(true, campaign.ship, campaign.primary_level)
		var max_h := campaign.hull_capacity()
		var dmg_f := 0.0 if (campaign.ship.is_empty() or max_h <= 0.0) else clampf(1.0 - campaign.hull / max_h, 0.0, 1.0)
		(station as StationHangar).set_player_hull_damage(dmg_f)
	camera.far = maxf(VectorArt.VIEW_DISTANCE, 750.0)
	if phase_log.is_empty() or phase_log[-1] != "market":
		phase_log.append("market")
	if campaign.home_manifest.has("xylo") and station is StationHangar:
		(station as StationHangar).add_clinic_reeds()
	mode = Mode.MARKET
	is_campaign = true
	display_ship.hide()
	_set_pointer(false)
	_set_ground_environment(false)
	sound.stop_all()
	if not campaign.tour_result.is_empty():
		_on_hangar_view_toggled(false)
		_show_campaign_result()
	elif not campaign.voyage.work.registered and hud.station_tab != "settings":
		_on_hangar_view_toggled(false)
		_open_sector_map(false)
		if not error.is_empty():
			hud.port_console.refresh(campaign, error)
	elif hud.station_tab == "hangar" and not campaign.ship.is_empty() and error.is_empty():
		hud.show_station_hangar(campaign, hangar_cam_preset)
		_on_hangar_view_toggled(true)
	elif hud.station_tab == "stats" and error.is_empty():
		_on_hangar_view_toggled(false)
		hud.show_station_stats(campaign)
	elif hud.station_tab == "settings" and error.is_empty():
		_on_hangar_view_toggled(false)
		hud.show_station_settings(campaign, settings)
	elif hud.station_tab == "sector" and error.is_empty() and not campaign.ship.is_empty():
		_on_hangar_view_toggled(false)
		_open_sector_map(false)
	else:
		_on_hangar_view_toggled(false)
		hud.show_market(campaign, error)
		if not error.is_empty():
			SynthAudio.play_ui(get_tree(), "ui_denied")

func _remember_station(destination: String) -> void:
	var page := hud.station_page()
	if page in ["menu", "saves", "title"] or page == destination:
		return
	hud.remember_station()
	hud.station_history.erase(page)
	hud.station_history.append(page)
	if hud.station_history.size() > 8:
		hud.station_history.pop_front()

func _station_back() -> void:
	if hud.mode == "sector" and is_instance_valid(hud.port_console) and hud.port_console.cancel_detail():
		return
	if hud.station_history.is_empty():
		if hud.station_tab == "menu":
			_show_market()
		else:
			_on_station_tab_requested("menu")
		return
	var page: String = hud.station_history.pop_back()
	_on_station_tab_requested(page, true)
	hud.restore_station_focus()

func _on_station_tab_requested(tab: String, returning := false) -> void:
	if not is_campaign or campaign == null or mode not in [Mode.MARKET, Mode.NAMED_GAMES] or not campaign.tour_result.is_empty():
		return
	var v := campaign.voyage
	if tab == "sunday" and not sunday_pay:
		return
	if not v.work.registered and tab not in ["sector", "work", "menu", "back", "saves", "settings", "title"]:
		return
	if tab == "back":
		_station_back()
		return
	if mode == Mode.NAMED_GAMES:
		if named_games_origin != Mode.MARKET or hud.mode != "named_games":
			return
		mode = Mode.MARKET
	if tab == "saves":
		_open_named_games()
		return
	var shortcut := tab
	if tab == "distress":
		if not campaign.has_distress_signal():
			return
		tab = "system"
	elif tab == "sector" and v.enabled:
		tab = "chart" if v.work.registered else "work"
	elif tab == "market":
		tab = "fleet"
	elif tab in ["hull", "fuel"]:
		tab = "services"
	elif tab == "crane":
		tab = "work"
	elif tab in ["jobs", "active_job"]:
		tab = "cantina" if Atlas.has_pub(v.system_id) else "bbs"
		if not v.contract.is_empty():
			tab = "cantina"
		elif not v.board.active.is_empty():
			tab = "navy" if v.board.active.fleet >= 0 else "bbs"
		elif sunday_pay and v.sunday_guidance():
			tab = "sunday"
	if v.work.registered and campaign.ship.is_empty() and tab not in ["fleet", "menu", "saves", "settings", "stats", "hall", "title"]:
		hud.show_message("SELECT A REPLACEMENT HULL FIRST")
		return
	if not returning:
		_remember_station(tab)
		hud.station_history.erase(tab)
	else:
		hud.remember_station()
	_on_hangar_view_toggled(tab == "hangar")
	match tab:
		"fleet", "weapons":
			hud.ship_page = tab
			hud.show_market(campaign)
		"stats":
			hud.show_station_stats(campaign)
		"hangar":
			hud.show_station_hangar(campaign, hangar_cam_preset)
		"sector":
			_open_sector_map(false)
		"menu":
			hud.show_station_menu(campaign)
		"settings":
			hud.show_station_settings(campaign, settings)
		"hall":
			_show_hall_of_fame(returning and hud.hall_assisted)
		"title":
			show_title()
		_:
			if not v.enabled or tab not in FlightHUD.PortConsole.PAGES:
				return
			if hud.mode == "sector" and is_instance_valid(hud.port_console) and hud.port_console.is_inside_tree():
				hud.port_console.open(tab, "hangar" if shortcut == "crane" else "")
			else:
				hud.show_sector_map(campaign, tab)
				if shortcut == "crane":
					hud.port_console._choose_work(v.Work.JOBS.find("hangar"))
			if shortcut in ["fuel", "hull"]:
				hud.port_console.focus_service(shortcut)
			elif shortcut == "distress":
				hud.port_console._choose_on_map(0, true)

func _advance_docked_repairs(delta: float) -> void:
	if not is_campaign or campaign == null or campaign.voyage.enabled or campaign.ship.is_empty() or not (station is StationHangar):
		return
	var bay := station as StationHangar
	var max_h := campaign.hull_capacity()
	if max_h <= 0.0:
		bay.set_player_hull_damage(0.0)
		return
	if campaign.hull >= max_h:
		if bay.player_damage_fraction > 0.0:
			bay.set_player_hull_damage(0.0)
		return
	bay.set_player_hull_damage(clampf(1.0 - campaign.hull / max_h, 0.0, 1.0))
	if delta <= 0.0 or not bay.is_berth_repair_welding():
		return
	var rate := maxf(6.5, max_h * 0.085)
	campaign.hull = minf(max_h, campaign.hull + rate * delta)
	flight.max_hull = max_h
	flight.hull = campaign.hull
	var remaining_dmg := clampf(1.0 - campaign.hull / max_h, 0.0, 1.0)
	bay.set_player_hull_damage(remaining_dmg)
	var still_repairing := campaign.hull < max_h - 0.01
	hud.refresh_live_hull(campaign, still_repairing)
	if not still_repairing:
		campaign.hull = max_h
		flight.hull = max_h
		bay.set_player_hull_damage(0.0)
		hud.refresh_live_hull(campaign, false)
		if store != null:
			store.save_game(campaign)
		hud.show_message("HANGAR REPAIRS COMPLETE / HULL AT 100%")

func _show_campaign_result() -> void:
	mode = Mode.CAMPAIGN_COMPLETE
	sequence = ""
	hud.in_transit = false
	_set_pointer(false)
	sound.stop_all()
	computer_voice.stop_speech(true)
	if campaign.homecoming_pending:
		homecoming_clock = 0
		homecoming_knocks = 0
		var roll: String = computer_voice.boarding_lines["home_roll"].text
		hud.show_notice("ASTRA / ARRIVALS", ("VANGUARD RELAY · LARK\n" if campaign.voyage.enabled else "LARK\n") + roll, [])
		if not automated_session and automation.is_empty(): computer_voice.say_boarding("home_roll")
		return
	var tour_key := "%s:%d" % [campaign.operation_id, campaign.tour]
	if not automated_session and automation.is_empty() and DisplayServer.get_name() != "headless" and not CompletionSequence.completed_tours_shown.has(tour_key):
		CompletionSequence.completed_tours_shown[tour_key] = true
		CompletionSequence.launch_for_campaign(campaign.ship, campaign.primary_level, campaign.tour, true)
		get_tree().change_scene_to_file("res://completion.tscn")
		return
	hud.show_campaign_result(campaign.tour_result, [
		{"label": "CONTINUE / BEGIN TOUR %d" % (campaign.tour + 1), "action": _confirm_next_tour},
		{"label": "RETIRE / RECORD AND RETURN TO TITLE", "action": _retire_campaign},
		{"label": "HALL OF FAME", "action": _show_hall_of_fame},
		{"label": "HOW RANKS ARE CALCULATED", "action": _show_rank_rules},
		{"label": "REPLAY COMPLETION SEQUENCE", "action": _play_completion_sequence}
	], campaign.sector)

func _play_completion_sequence() -> void:
	CompletionSequence.launch_for_campaign(campaign.ship, campaign.primary_level, campaign.tour, true)
	get_tree().change_scene_to_file("res://completion.tscn")

func _advance_homecoming(delta: float) -> void:
	homecoming_clock += delta
	if homecoming_clock < 7 or computer_voice.policy.speaking: return
	if homecoming_knocks < 2:
		_play_story_knock()
		homecoming_knocks += 1
		homecoming_clock = 6.48 if homecoming_knocks == 1 else 5.2
		hud.show_notice("ASTRA / ARRIVALS", "[A knock on the hangar wall.]" if homecoming_knocks == 1 else "[Two knocks.]", [])
		return
	homecoming_clock = -1
	_finish_homecoming()

func _finish_homecoming() -> void:
	var next := campaign.copy()
	next.homecoming_pending = false
	if _save_campaign(next, _finish_homecoming): _show_campaign_result()

func _show_rank_rules() -> void:
	var ladder: Array[String] = []
	for i in range(CampaignHonors.RANKS.size()):
		ladder.append("%d: %s" % [CampaignHonors.THRESHOLDS[i], CampaignHonors.RANKS[i]])
	hud.show_notice("CAMPAIGN RATING / 1000 POINTS", "Accuracy: up to 300 (hit ratio; at least 20 shots).\nCombat: up to 300 (100,000 combat score reaches the cap).\nSurvival: 250 minus 75 per ejection and 1 per 4 hull damage; minimum zero.\nStreak: 6 per best consecutive kill, capped at 150 (25 kills).\nOnly this tour counts. Spending never lowers your rank.\nLegacy damage is unknown: no survival points until a fully tracked tour.\n\n" + "\n".join(ladder), [{"label": "BACK TO CAMPAIGN DEBRIEF", "action": _show_campaign_result}])

func _confirm_next_tour() -> void:
	var health: float = 100 * (1.0 + 0.25 * mini(campaign.tour, 4))
	hud.show_notice("BEGIN TOUR %d?" % (campaign.tour + 1), "Record this completed tour and begin a new six-world tour with fresh clears/statistics.\nKeep your ship, upgrades, credits, ammunition, lifetime totals and replay access.\nEnemy and boss health: %.0f%% (rounded up to whole hit points).\nFlight speed, enemy damage, projectiles, hazards, timers and rewards are unchanged." % health, [
		{"label": "RECORD RESULT AND BEGIN NEXT TOUR", "action": _begin_next_tour},
		{"label": "CANCEL", "action": _show_campaign_result}
	])

func _hall_store() -> HallOfFameStore:
	return HallOfFameStore.new("user://hall_of_fame.json" if store.path == "user://campaign.json" else store.path + ".hall-of-fame.json")

func _record_completed_tour(retry: Callable) -> bool:
	var hall: HallOfFameStore = _hall_store()
	if hall.record_tour(campaign.tour_result) == OK:
		return true
	mode = Mode.SAVE_ERROR
	push_error(hall.message)
	hud.show_notice("RESULT COULD NOT BE RECORDED", hall.message + "\nYour completed campaign checkpoint is retained.", [
		{"label": "RETRY", "action": retry},
		{"label": "BACK TO COMPLETED CAMPAIGN", "action": _show_campaign_result}
	])
	return false

func _retire_campaign() -> void:
	if _record_completed_tour(_retire_campaign):
		show_title()
		hud.show_message("RESULT RECORDED / COMPLETED CAMPAIGN REMAINS RESUMABLE")

func _begin_next_tour() -> void:
	var next: CampaignState = campaign.copy()
	var error: String = next.continue_tour()
	if not error.is_empty():
		hud.show_message(error)
		return
	if not _record_completed_tour(_begin_next_tour):
		return
	if _save_campaign(next, _begin_next_tour):
		_show_market()
		hud.show_message("TOUR %d READY / CHOOSE A SECTOR WHEN EQUIPPED" % campaign.tour)

func _show_hall_of_fame(assisted_records: bool = false) -> void:
	var from_docked := is_campaign and campaign != null and campaign.tour_result.is_empty() and mode in [Mode.MARKET, Mode.NAMED_GAMES]
	var back: Callable = _station_back if from_docked else (_show_campaign_result if is_campaign and not campaign.tour_result.is_empty() else hud.show_menu.bind("extras", settings))
	var hall: HallOfFameStore = _hall_store()
	if hall.load_records() != OK:
		push_error(hall.message)
		hud.show_notice("HALL OF FAME NEEDS ATTENTION", hall.message + "\nExisting records have not been changed.", [{"label": "BACK", "action": back}])
		return
	hud.show_hall_of_fame(hall.ranked(assisted_records), assisted_records, back, _show_hall_of_fame.bind(not assisted_records), campaign if from_docked else null)

func _market_purchase(item: String) -> void:
	if installation != null:
		return
	var first_ship := not campaign.voyage.work.registered
	var next: CampaignState = campaign.copy()
	var error: String = next.switch_hull(item.trim_prefix("switch:")) if item.begins_with("switch:") else next.purchase(item)
	if not error.is_empty():
		_show_market(error)
		return
	if _save_campaign(next, func() -> void: _market_purchase(item)):
		if first_ship:
			hud.reset_station()
			hud.first_ship_tip = true
			hud.station_tab = "sector"
			_reset_hangar_overview()
		_show_market()
		if not first_ship:
			hud.restore_station_focus()
		elif item == "repair" and not automated_session and automation.is_empty() \
				and (SundayCinema.enabled() or SundayCinema.default_intro_enabled()):
			await _play_sunday_cinema(SundayCinema.CLEARANCE, false)
			return
		SynthAudio.play_ui(get_tree(), "market_purchase")
		if first_ship:
			_voice_event("docking")
		elif item == "emergency":
			_voice_event("rescue_purchased")
		elif item == "primary":
			computer_voice.cancel_group("primary")
			_voice_event(["primary_pulse", "primary_quad", "primary_tachyon"][campaign.primary_level])
		elif item not in ["ammo", "flare_reload"]:
			_voice_event("upgrade")
		# The initial mount repair has its own clearance film, even when playback is disabled.
		if not first_ship:
			_start_installation(item)

func _select_secondary(weapon: String) -> void:
	if not is_campaign or mode not in [Mode.PAUSE, Mode.MARKET]:
		hud.show_message("SWITCH WEAPON STATIONS WHILE PAUSED OR DOCKED")
		return
	if mode == Mode.MARKET:
		var next: CampaignState = campaign.copy()
		var error: String = next.select_secondary(weapon)
		if not error.is_empty():
			_show_market(error)
		elif _save_campaign(next, func() -> void: _select_secondary(weapon)):
			_show_market()
	else:
		var error: String = campaign.select_secondary(weapon)
		if not error.is_empty():
			hud.show_message(error)
			return
		hud.show_menu("pause", settings)
		hud.show_message("%s SELECTED / %d ORDNANCE PER USE" % [CampaignState.SECONDARIES[weapon]["name"].to_upper(), CampaignState.SECONDARIES[weapon]["ammo"]])

func _depart_market(destination: String, relief := false) -> void:
	var next: CampaignState = campaign.copy()
	var error: String = next.depart(destination, relief)
	if not error.is_empty():
		if relief:
			hud.port_console.refresh(campaign, error)
		else:
			_show_market(error)
		return
	_launch_selected(next, true)

func _launch_selected(next: CampaignState, from_market: bool) -> void:
	if not _save_campaign(next, _launch_selected.bind(next, from_market)):
		return
	if from_market:
		_prepare_launch(true)
	else:
		is_campaign = true
		god_mode = false
		_load_phase()

func _toggle_debug() -> void:
	if mode == Mode.DEBUG:
		_debug_action("close")
	elif mode in [Mode.FLIGHT, Mode.PAUSE, Mode.MARKET, Mode.TITLE, Mode.CAMPAIGN_COMPLETE]:
		debug_previous = mode
		mode = Mode.DEBUG
		_set_pointer(false)
		sound.pause_sounds(true)
		computer_voice.pause_speech(true)
		var cur_ship := campaign.ship if (is_campaign and campaign != null) else cockpit_skin
		hud.show_debug(god_mode, zero_heat, infinite_ammo, one_hit_kill, cur_ship)

func _play_sunday_cinema(clip_or_code: String, theater: bool, hull := "") -> void:
	computer_voice.stop_speech(true)
	var was_music_paused := music.paused if music != null else false
	if music != null:
		music.set_paused(true)
	var muted := bool(settings.get("mute", false))
	if theater:
		await SundayCinema.new().play_film(self, clip_or_code, hull, muted)
	else:
		await SundayCinema.new().play(self, clip_or_code, muted)
	if music != null:
		music.set_paused(was_music_paused)

func _play_starting_sequence() -> void:
	if (SundayCinema.enabled() or SundayCinema.default_intro_enabled()) and Engine.get_main_loop().get_script() == null and not automated_session:
		sound.stop_all()
		if mode != Mode.TITLE:
			show_title()
		await _play_sunday_cinema(SundayCinema.INTRO, false)
		return
	_play_two_knocks_prologue()

func _play_two_knocks_prologue() -> void:
	sound.stop_all()
	var result := get_tree().change_scene_to_file("res://opening.tscn")
	if result != OK:
		push_error("Cannot replay opening: " + error_string(result))
		hud.show_message("COULD NOT PLAY STARTING SEQUENCE")

func _debug_action(action: String) -> void:
	if action == "close":
		if debug_previous == Mode.MARKET:
			_show_market()
		elif debug_previous == Mode.CAMPAIGN_COMPLETE:
			_show_campaign_result()
		elif debug_previous == Mode.FLIGHT:
			mode = Mode.PAUSE
			resume_flight()
		elif debug_previous == Mode.PAUSE:
			mode = Mode.PAUSE
			hud.show_menu("pause", settings)
		else:
			show_title()
		return
	if action == "play_opening":
		_play_starting_sequence()
		return
	if action == "play_completion":
		var ship_id := campaign.ship if (campaign != null and not campaign.ship.is_empty()) else (cockpit_skin if not cockpit_skin.is_empty() else "titan")
		var prim_lvl := campaign.primary_level if campaign != null else gun_level_displayed
		var tour_num := campaign.tour if campaign != null else 1
		var return_docked := is_campaign and debug_previous in [Mode.MARKET, Mode.CAMPAIGN_COMPLETE]
		sound.stop_all()
		computer_voice.stop_speech(true)
		CompletionSequence.launch_for_campaign(ship_id, prim_lvl, tour_num, return_docked)
		get_tree().change_scene_to_file("res://completion.tscn")
		return
	var ship_select: bool = CampaignState.SHIPS.has(action)
	var known: bool = ship_select or action in ["reset_credits", "refill", "max", "god", "zero_heat", "infinite_ammo", "one_hit", "kill_boss", "all_ships"]
	var sector_warp: bool = action.begins_with("sector:") and SectorCatalog.AVAILABLE.has(action.trim_prefix("sector:"))
	if not known and not sector_warp and not (action.begins_with("phase:") and CampaignState.PHASES.has(action.trim_prefix("phase:"))):
		hud.show_message("UNKNOWN DEVELOPER ACTION")
		return
	if action == "kill_boss" and (boss == null or boss.defeated()):
		hud.show_message("NO ACTIVE BOSS TO DEFEAT")
		return
	var new_debug_mission: bool = not is_campaign
	if new_debug_mission:
		store = CampaignStore.new("user://debug_campaign.json" if automation.is_empty() else normal_save_path)
		campaign = CampaignState.new()
		is_campaign = true
	var next: CampaignState = campaign.copy() if new_debug_mission or mode == Mode.MARKET or debug_previous == Mode.MARKET else _snapshot()
	if not next.voyage.work.registered:
		hud.show_message("FINISH THE STATION APPRENTICESHIP FIRST")
		return
	if not next.tour_result.is_empty():
		hud.show_message("CONTINUE TO THE NEXT TOUR BEFORE CHANGING A COMPLETED RESULT")
		return
	var next_god: bool = not god_mode if action == "god" else god_mode
	var next_zero_heat: bool = not zero_heat if action == "zero_heat" else zero_heat
	var next_infinite_ammo: bool = not infinite_ammo if action == "infinite_ammo" else infinite_ammo
	var next_one_hit: bool = not one_hit_kill if action == "one_hit" else one_hit_kill
	next.assisted = true
	if next.ship.is_empty() and (sector_warp or action in ["max", "refill", "all_ships"] or (action.begins_with("phase:") and action != "phase:market")):
		next._equip_hull("rook")
	if ship_select:
		if next.voyage.free_hold(action) < 0 or next.voyage.board.active.get("cabins", 0) > next.voyage.cabin_limit(action):
			hud.show_message("UNLOAD CARGO OR COMPLETE THE PASSENGER CONTRACT FIRST")
			return
		if next.ship != action:
			next._equip_hull(action)
	elif action == "all_ships":
		for hull_id: String in ["rook", "hawk", "titan", "bastion"]:
			if hull_id != next.ship and not next.parked_ships.has(hull_id):
				next.parked_ships.append(hull_id)
	if action == "reset_credits":
		next.credits = 0
	elif action in ["max", "refill"]:
		if next.voyage.enabled:
			next.voyage.fuel = next.voyage.tank_capacity(next.ship)
		next.secondary = true
		next.ammo = int(CampaignState.SHIPS[next.ship]["ammo"])
		if action == "max":
			if next.voyage.enabled:
				next.autopilot = true
				next.voyage.drive = Atlas.RANGES.size() - 1
				for fitting in next.voyage.FLAGS:
					next.voyage.set(fitting, true)
			next.primary_level = 2
			next.shield_level = 2
			next.heat_sink_level = 2
			next.hull_armor_level = 2
			next.tractor = true
			next.swarm_launcher = true
			next.emp_launcher = true
			next.countermeasures = true
		if next.countermeasures:
			next.flares = CampaignState.FLARE_CAPACITY
	if new_debug_mission or sector_warp or ship_select or action in ["all_ships", "refill", "max"]:
		next.hull = next.hull_capacity()
		next.shields = next.shield_capacity()
	if next.voyage.enabled and (sector_warp or action.begins_with("phase:")):
		var v := next.voyage
		v.leave_encounter()
		if sector_warp or action != "phase:market":
			var sector := action.trim_prefix("sector:") if sector_warp else next.sector
			v.system_id = Atlas.RESCUES.find_key(sector)
			v.orbit = 0
			if not v.visited.has(v.system_id):
				v.visited.append(v.system_id)
			v.hints.erase(v.system_id)
			var port := str(v.system_id)
			v.visits[port] = int(v.visits.get(port, 0)) | 1
		if sector_warp:
			next.rescue_method = ""
			next.vespera_boarding = ""
	if action.begins_with("phase:"):
		next.phase = action.trim_prefix("phase:")
		if next.phase == "market":
			next.dock(false)
	if sector_warp:
		next.sector = action.trim_prefix("sector:")
		next.phase = "launch"
		next.sortie_id += 1
		next.last_result = "departed"
		next.break_combo()
		next.sortie_start_shots = next.stats["shots"]
		next.sortie_start_hits = next.stats["hits"]
	if not _save_campaign(next, func() -> void: _debug_action(action)):
		return
	god_mode = next_god
	zero_heat = next_zero_heat
	infinite_ammo = next_infinite_ammo
	one_hit_kill = next_one_hit
	if action == "kill_boss":
		for part in [boss.parts[0], boss.parts[1], boss.core]:
			if not part.destroyed:
				part.unlocked = true
				part.receive_hit(part.armor)
				_spawn_breakup(part, true)
				flight.destroyed += 1
		campaign.stats["bosses"] += 1
		_start_boss_destruction()
		hud.show_message("DEVELOPER BOSS DEFEAT / NO COMBAT REWARD")
	_set_cockpit(campaign.ship, campaign.primary_level)
	if next.phase == "market":
		_show_market()
	elif new_debug_mission or sector_warp or action.begins_with("phase:"):
		_load_phase()
	else:
		flight.configure_campaign(campaign)
		flight.zero_heat = zero_heat
		_apply_settings()
		mode = Mode.DEBUG
		hud.show_debug(god_mode, zero_heat, infinite_ammo, one_hit_kill, campaign.ship)

func _parse_automation() -> void:
	var reduced: bool = false
	for argument in OS.get_cmdline_user_args():
		if argument in preload("res://scripts/launch.gd").AUTOMATION:
			automation = argument
		elif argument.begins_with("--capture-dir="):
			screenshot_directory = argument.trim_prefix("--capture-dir=")
		elif argument == "--reduced-effects":
			reduced = true
		elif argument.begins_with("--campaign-save="):
			normal_save_path = argument.trim_prefix("--campaign-save=")
		elif argument == "--profile-frames":
			profile_frames = true
		elif argument == "--real-time":
			automation_realtime = true
		elif argument == "--with-music":
			automation_music = true
		elif argument == "--hazard-route":
			automation_hazard = true
		elif argument.begins_with("--validation-ship="):
			automation_ship = argument.trim_prefix("--validation-ship=")
		elif argument.begins_with("--validation-primary="):
			var value: String = argument.trim_prefix("--validation-primary=")
			if not value.is_valid_int() or int(value) not in [0, 1, 2]:
				push_error("Validation primary must be 0, 1 or 2.")
				get_tree().quit(1)
				return
			automation_primary = int(value)
		elif argument.begins_with("--validation-sector="):
			automation_sector = argument.trim_prefix("--validation-sector=")
		elif argument.begins_with("--validation-tour="):
			var value: String = argument.trim_prefix("--validation-tour=")
			if not value.is_valid_int() or int(value) < 1 or int(value) > 5:
				push_error("Validation tour must be from one through five.")
				get_tree().quit(1)
				return
			automation_tour = int(value)
		elif argument == "--frost-damage-only":
			automation_frost_damage_only = true
	if "--sunday-pay" in OS.get_cmdline_user_args() and automation.is_empty() and normal_save_path == "user://campaign.json":
		normal_save_path = "user://sunday-pay.json"
	if not automation.is_empty():
		automated_session = true
		PilotBindings.install()
		if DisplayServer.get_name() != "headless":
			get_window().unresizable = true
			get_window().unfocusable = true
			get_window().mouse_passthrough = true
			get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
			get_window().content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
			get_window().content_scale_size = Vector2i(1920, 1080)
			get_window().content_scale_factor = 1.0
		if not CampaignState.SHIPS.has(automation_ship):
			push_error("Unknown validation ship: " + automation_ship)
			get_tree().quit(1)
			return
		if not SectorCatalog.AVAILABLE.has(automation_sector):
			push_error("Unknown validation sector: " + automation_sector)
			get_tree().quit(1)
			return
		if normal_save_path == "user://campaign.json":
			normal_save_path = "user://validation_campaign.json"
		settings["graphics_quality"] = 0 if reduced else 1
		settings["reduced_effects"] = reduced
		settings["shake"] = true
		settings["response"] = 1
		_apply_settings()
		DisplayServer.window_set_size(Vector2i(1920, 1080))
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		AudioServer.set_bus_mute(0, true)
		print("VALIDATION_PROFILE resolution=1920x1080 reduced_effects=", reduced, " flight_response=", flight.response,
			" graphics=", GRAPHICS_NAMES[int(settings["graphics_quality"])], " scale_3d=", get_viewport().scaling_3d_scale)
		print("VALIDATION_SCENARIO ship=", automation_ship, " primary=", automation_primary, " sector=", automation_sector, " tour=", automation_tour, " frost_slowdown=", not automation_frost_damage_only, " realtime=", automation_realtime, " max_fps=", Engine.max_fps)
		if profile_frames:
			RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
			RenderingServer.viewport_set_measure_render_time(hud.instrument_viewport.get_viewport_rid(), true)

func _run_automation(delta: float) -> void:
	automation_time += delta
	if automation == "--voice-test":
		_run_voice_test()
		return
	if automation == "--music-test":
		_run_music_test()
		return
	if automation == "--campaign-test":
		_run_campaign_automation()
		return
	if boss != null and boss.cloak != null:
		automation_saw_cloak = automation_saw_cloak or boss.cloak.active()
	if automation in ["--branch-benchmark", "--ground-benchmark"]:
		_run_branch_benchmark()
		return
	if automation == "--launch-benchmark":
		_run_launch_benchmark()
		return
	if automation in ["--orbit-benchmark", "--boss-benchmark", "--entry-benchmark"]:
		_run_space_benchmark()
		return
	if automation in ["--belt-benchmark", "--mining-test"]:
		_run_belt_automation()
		return
	if automation == "--mission-test":
		_run_mission_automation()
		return
	if automation_stage == 0 and automation_time > 1.0:
		automation_stage = 1
		await _capture("briefing.png")
		start_flight()
		AudioServer.set_bus_mute(0, true)
	if automation == "--benchmark":
		if mode == Mode.FLIGHT:
			_automated_aim()
		elif mode == Mode.COMPLETE:
			_finish_automation()
		return
	if automation_stage == 1 and automation_time > 5.0:
		automation_stage = 2
		await _capture("flight.png")
		pause_flight()
		pause_snapshot = flight.elapsed
	elif automation_stage == 2 and automation_time > 6.0:
		automation_stage = 3
		_check(is_equal_approx(flight.elapsed, pause_snapshot), "Pause freezes mission time")
		await _capture("pause.png")
		resume_flight()
	elif automation_stage == 3 and automation_time > 8.0:
		automation_stage = 4
		_check(flight.elapsed > pause_snapshot, "Resume advances mission time")
		_check(flight.offset.abs().x <= FlightState.CORRIDOR.x, "Ship remains inside corridor")
		_change_setting("reduced_effects", true)
		await _capture("reduced.png")
		_finish_automation()
	if mode == Mode.FLIGHT:
		_automated_aim()

func _run_music_test() -> void:
	if automation_stage != 0:
		return
	automation_stage = 1
	if DisplayServer.get_name() == "headless":
		_check(false, "Packaged music verification requires native audio")
		_finish_automation()
		return
	music.request_scene("xylo")
	music.set_level(70, false)
	music.set_paused(false)
	await get_tree().create_timer(5).timeout
	var bus: int = AudioServer.get_bus_index(music.bus_name)
	_check(music.current == "xylo" and music.players[music.active].get_playback_position() > 4 and AudioServer.get_bus_peak_volume_left_db(bus, 0) > -65, "Packaged Xylo soundtrack plays through its native audio bus")
	var position: float = music.players[music.active].get_playback_position()
	music.set_paused(true)
	await get_tree().create_timer(0.3).timeout
	_check(absf(music.players[music.active].get_playback_position() - position) < 0.06, "Packaged soundtrack pauses without advancing")
	music.set_paused(false)
	music.request_scene("station")
	await get_tree().create_timer(4.5).timeout
	_check(music.current == "station" and music.players[music.active].playing and not music.players[1 - music.active].playing, "Docking crossfades to the station theme and releases the previous recording")
	music.set_level(0, false)
	_check(not music.players[0].playing and not music.players[1].playing, "Packaged music volume zero stops playback")
	_finish_automation()

func _run_voice_test() -> void:
	if DisplayServer.get_name() == "headless":
		_check(false, "Packaged speech validation requires native audio")
		_finish_automation()
		return
	if automation_stage == 0 and automation_time > 1:
		automation_stage = 1
		computer_voice.set_level(70, false)
		_check(computer_voice.failure_message.is_empty() and computer_voice.say("reactor_balanced"), "Packaged voice catalog and recording load successfully")
	if automation_stage == 1:
		var index: int = AudioServer.get_bus_index(computer_voice.bus_name)
		if index >= 0:
			automation_voice_peak = maxf(automation_voice_peak, AudioServer.get_bus_peak_volume_left_db(index, 0))
		if automation_time > 2:
			_check(computer_voice.player != null and computer_voice.player.get_playback_position() > 0.1 and automation_voice_peak > -65, "Packaged speech produces real processed audio while master output stays muted")
			_check(AudioServer.is_bus_mute(0) and not computer_voice.say_route(true), "Audio validation is inaudible and route banter cannot interrupt it")
			computer_voice.stop_speech()
			_finish_automation()

func _automated_aim() -> void:
	if is_campaign and campaign.phase == "ground" and ground_branch != null:
		if not ground_branch.route.locked and flight.distance > GroundRoute.FORK - 100:
			cursor = get_viewport().get_visible_rect().size * Vector2(0.65 if automation_hazard else 0.35, 0.5)
			Input.action_release("primary")
			return
		if ground_branch.route.selected:
			for supply in ground_branch.supplies:
				if supply.active and not camera.is_position_behind(supply.global_position) and camera.global_position.distance_to(supply.global_position) < 140:
					cursor = camera.unproject_position(supply.global_position)
					Input.action_release("primary")
					return
	if automation == "--boss-benchmark" and not thermal_sweeps.is_empty():
		cursor = get_viewport().get_visible_rect().size * Vector2(0.5, 0.1)
		Input.action_release("primary")
		automation_saw_sweep = automation_saw_sweep or thermal_sweeps[0].age >= ThermalSweep.WARNING
		return
	if is_campaign and campaign.phase == "asteroids":
		cursor = get_viewport().get_visible_rect().size * 0.5
		Input.action_release("primary")
		if automation == "--mission-test" and campaign.stats["guardians" if campaign.sector == "xylo" else "pirates"] == 0 and flight.heat < 72:
			for target in targets:
				if target is PirateSkirmisher and not target.destroyed and not target.expired and not camera.is_position_behind(target.global_position):
					cursor = camera.unproject_position(target.global_position)
					fire_armed = true
					Input.action_press("primary")
					break
		return
	if is_campaign:
		if flight.evade_cooldown <= 0.0:
			for incoming_missile in missiles:
				if incoming_missile.active and not incoming_missile.diverted and camera.position.distance_to(incoming_missile.position) < 55.0:
					var evade := InputEventAction.new()
					evade.action = "evade"
					evade.pressed = true
					_unhandled_input(evade)
					break
		if flight.heat > 72.0 or flight.overheat_remaining > 0.0:
			auto_burst_cooling = true
		elif flight.heat < 28.0:
			auto_burst_cooling = false
		if auto_burst_cooling:
			_automated_route("shields")
			var viewport: Vector2 = get_viewport().get_visible_rect().size
			cursor = Vector2(viewport.x * (0.5 + sin(flight.elapsed * 2.0) * 0.34), viewport.y * 0.2)
			Input.action_release("primary")
			return
		_automated_route("weapons")
		for missile in missiles:
			if missile.active and not missile.diverted and camera.position.distance_to(missile.position) < 230 and not camera.is_position_behind(missile.position):
				cursor = camera.unproject_position(missile.position).clamp(Vector2.ZERO, get_viewport().get_visible_rect().size)
				fire_armed = true
				Input.action_press("primary")
				return
	var candidates: Array[RangeTarget] = targets.duplicate()
	if ground_branch != null and campaign != null and campaign.phase == "ground" and ground_branch.route.selected:
		for turret in ground_branch.turrets:
			if not turret.destroyed and camera.global_position.distance_to(turret.global_position) < 350:
				candidates.erase(turret)
				candidates.push_front(turret)
	if boss != null:
		for turret in boss.turrets:
			candidates.erase(turret)
			candidates.push_front(turret)
		if boss.thermal_emitter != null:
			candidates.erase(boss.thermal_emitter)
			candidates.push_front(boss.thermal_emitter)
	if is_instance_valid(director.tracked):
		candidates.erase(director.tracked)
		candidates.push_front(director.tracked)
	if is_campaign and campaign.stats["radars"] == 0:
		for target in targets:
			if target is RadarDish and not target.destroyed and camera.global_position.distance_to(target.global_position) < 300 and not camera.is_position_behind(target.global_position):
				candidates.erase(target)
				candidates.push_front(target)
				break
	if mission_world != null:
		for web in mission_world.webs:
			if not web.disabled and camera.global_position.distance_to(web.global_position) < 150:
				candidates.erase(web.nodes[0])
				candidates.push_front(web.nodes[0])
	for target in candidates:
		if ground_branch != null and (target is GroundTurret or target is EnemyFighter) and not ground_branch.engages(target, flight.distance):
			continue
		if target is Asteroid and target.indestructible:
			continue
		if is_campaign and target is EnemyFighter and target.web_layer and campaign.stats["webs"] == 0:
			continue
		if automation == "--boss-benchmark" and target is ThermalEmitter and not automation_saw_sweep:
			continue
		if automation == "--boss-benchmark" and target is DroneBay and mission_world.drone_launches == 0:
			continue
		if not target.destroyed and camera.position.distance_to(target.global_position) > 20.0 and not camera.is_position_behind(target.global_position) and (not target is BossPart or target.unlocked):
			cursor = camera.unproject_position(target.aim_point()).clamp(Vector2.ZERO, get_viewport().get_visible_rect().size)
			break
	fire_armed = true
	Input.action_press("primary")

func _automated_route(power: String) -> void:
	if flight.power_mode == power:
		return
	var route := InputEventAction.new()
	route.action = "power_" + power
	route.pressed = true
	_unhandled_input(route)

func _run_branch_benchmark() -> void:
	if mode == Mode.SAVE_ERROR or mode == Mode.MARKET or automation_time > 140.0:
		_check(false, "Ground validation reached a save error, ejection or timeout")
		_finish_automation()
		return
	if automation_stage == 0 and automation_time > 1.0:
		automation_stage = 1
		automation_hazard = automation == "--branch-benchmark" or automation_hazard
		store = CampaignStore.new(normal_save_path)
		campaign = CampaignState.new()
		campaign.sector = automation_sector
		campaign.primary_level = automation_primary
		campaign.ship = automation_ship
		campaign.hull = campaign.hull_capacity()
		campaign.shields = campaign.shield_capacity()
		campaign.secondary = true
		campaign.countermeasures = true
		campaign.assisted = true
		is_campaign = true
		god_mode = false
		_load_phase()
	if mode == Mode.FLIGHT and campaign.phase == "ground":
		_automated_aim()
		for moment in [22, 36, 49, 65, 75]:
			var mark: String = "branch-%d" % moment
			if flight.elapsed > moment and not capture_marks.has(mark):
				capture_marks[mark] = true
				_capture(mark + ".png")
	elif mode == Mode.FLIGHT and campaign.phase == "ground_boss":
		_check(ground_branch.route.selected == automation_hazard and ground_branch.route.completed == automation_hazard, "The ground benchmark follows the requested safe/hazard route through rejoin")
		var collected: int = 0
		for supply in ground_branch.supplies:
			if not supply.active:
				collected += 1
		if automation_hazard:
			_check(collected == 3 and flight.ammo == 2 and campaign.flares == 1, "The live flight collects all three supplies into their distinct inventories")
		_check(flight.hull > 0 and not god_mode, "The ground course reaches its boss without invincibility")
		_check(largest_phase_jump < 0.25 and largest_phase_turn < 0.02, "Rejoining the canyon preserves the boss handoff")
		print("GROUND_RESULT hazard=%s pickups=%d ordnance=%d flares=%d hull=%.1f" % [automation_hazard, collected, flight.ammo, campaign.flares, flight.hull])
		_finish_automation()

func _run_belt_automation() -> void:
	if mode == Mode.SAVE_ERROR or automation_time > 240.0:
		_check(false, "Belt validation reached a save error or timeout")
		_finish_automation()
		return
	if automation_stage == 0 and automation_time > 1.0:
		automation_stage = 1
		store = CampaignStore.new(normal_save_path)
		campaign = CampaignState.new()
		campaign.sector = automation_sector
		campaign.primary_level = automation_primary
		campaign.phase = "asteroids"
		campaign.assisted = true
		campaign.tractor = automation == "--mining-test"
		is_campaign = true
		god_mode = false
		_load_phase()
	if mode == Mode.FLIGHT:
		cursor = get_viewport().get_visible_rect().size * 0.5
		Input.action_release("primary")
		if automation == "--mining-test" and flight.heat < 72:
			var needs_mineral: bool = campaign.stats["minerals"] == 0 and mineral_pickups.is_empty()
			var needs_chain: bool = campaign.stats["minerals"] > 0 and campaign.stats["chain_rocks"] == 0 and volatile_blasts.is_empty()
			for target in targets:
				if not (target is Asteroid or target is EggShip) or target.destroyed or not target.near_pass:
					continue
				var distance: float = camera.global_position.distance_to(target.global_position)
				if camera.is_position_behind(target.global_position) or distance < 55 or distance > 210:
					continue
				var useful: bool = needs_mineral and target.cargo if target is EggShip else (needs_mineral and target.mineral) or (needs_chain and target.volatile)
				if useful:
					cursor = camera.unproject_position(target.global_position)
					fire_armed = true
					Input.action_press("primary")
					break
		if automation == "--mining-test":
			for moment in [5.0, 25.0, 45.0]:
				var key: String = "belt-%.0f" % moment
				if flight.elapsed >= moment and not capture_marks.has(key):
					capture_marks[key] = true
					_capture(key + ".png")
		if hud.tractor_active and not capture_marks.has("tractor"):
			capture_marks["tractor"] = true
			_capture("tractor-collection.png")
		if not volatile_blasts.is_empty() and not capture_marks.has("volatile"):
			capture_marks["volatile"] = true
			_capture("volatile-chain.png")
	if mode == Mode.MARKET:
		_check(campaign.last_result == "completed" and is_equal_approx(flight.elapsed, 60.0), "Dense asteroid field lasts 60 active seconds and docks normally")
		_check(sequence_log.has("belt_climb") and mission_world != null and world == mission_world, "Belt pull-up retains the asteroid world all the way into docking")
		if automation == "--mining-test":
			_check(campaign.stats["minerals"] > 0, "Visible mineral cores are mined and collected during real flight")
			if campaign.sector == "xylo":
				_check(campaign.stats["eggs"] > 0 and rock_fragments.is_empty(), "Biological cargo comes from egg ships without spawning asteroid fragments")
			else:
				_check(campaign.stats["chain_rocks"] > 0, "A shot volatile asteroid triggers a real chain reaction")
			var loaded := CampaignStore.new(store.path)
			_check(loaded.load_game() == OK and loaded.state.tractor and loaded.state.stats["minerals"] == campaign.stats["minerals"], "Tractor and mining totals persist after docking")
		else:
			_check(flight.impacts == 0, "Safe nominal autopilot route avoids the denser field")
		print("BELT_RESULT minerals=%d mineral_credits=%d chain_rocks=%d impacts=%d" % [campaign.stats["minerals"], campaign.mineral_credits, campaign.stats["chain_rocks"], flight.impacts])
		_finish_automation()
	elif mode == Mode.TRANSITION and sequence_time > 2.0:
		var key: String = "belt-transit-" + sequence
		if not screenshot_directory.is_empty() and not capture_marks.has(key):
			capture_marks[key] = true
			_capture(key + ".png")

func _run_space_benchmark() -> void:
	if mode == Mode.SAVE_ERROR or mode == Mode.MARKET or automation_time > 180.0:
		_check(false, "Orbital benchmark reached a save error, ejection, or timeout")
		_finish_automation()
		return
	if automation_stage == 0 and automation_time > 1.0:
		automation_stage = 1
		store = CampaignStore.new(normal_save_path)
		campaign = CampaignState.new()
		campaign.sector = automation_sector
		campaign.phase = "orbit" if automation == "--orbit-benchmark" else "orbit_boss"
		campaign.primary_level = automation_primary
		campaign.assisted = true
		is_campaign = true
		god_mode = false
		_load_phase()
	if mode == Mode.FLIGHT:
		if automation == "--orbit-benchmark" and campaign.phase == "orbit_boss" and flight.elapsed >= 5:
			_check(approaching_boss == null and boss == mission_world.boss and sequence_log.has("blockade_exit"), "Orbital benchmark reaches the already-visible boss after its automatic intercept turn")
			_check(largest_phase_jump < 0.25 and largest_phase_turn < 0.02 and retired_world == null, "Boss activation preserves camera continuity and retires only the departed dogfight scene")
			_finish_automation()
			return
		if automation == "--entry-benchmark" and campaign.phase == "asteroids" and flight.elapsed >= 5:
			_check(sequence_log.has("belt_transfer") and approaching_belt == null and retired_world == null and mission_world.phase == "asteroids", "Normal-speed pull-up reaches the prepared belt and retires only the distant wreckage")
			_check(largest_phase_jump < 0.25 and largest_phase_turn < 0.02 and flight.impacts == 0, "Belt entry remains continuous and collision-free")
			_finish_automation()
			return
		_automated_aim()
	elif mode == Mode.TRANSITION and sequence == "blockade_exit" and not capture_marks.has("orbital-stage-completed"):
		capture_marks["orbital-stage-completed"] = true
		_check(mission_world.orbit_cleared() and mission_world.defeated.size() == mission_world.wave_limit * MissionWorld.WAVE_SIZE and flight.hull > 0, "Every orbital fighter was destroyed at normal speed without invincibility")
		_check(campaign.stats["webs"] > 0, "Orbital benchmark includes real deployed and disabled tripwires")
		_check(flight.primary_level == automation_primary and flight.hits > 0 and flight.hits <= flight.shots and campaign.stats["hits"] <= campaign.stats["shots"], "Orbital benchmark uses the requested primary with bounded projectile/tick accuracy")
	elif automation == "--boss-benchmark" and mode == Mode.TRANSITION and sequence == "orbital_victory" and sequence_time >= FlightDirector.VICTORY_DURATION * 0.5:
		_check(boss.defeated() and flight.hull > 0, "Capital ship is defeated at normal speed without invincibility")
		if campaign.sector == "cryo":
			_check(mission_world.drone_launches >= 2, "Hydra benchmark includes launched drones and final destruction")
		elif campaign.sector == "vespera":
			_check(automation_saw_cloak, "Nyx benchmark includes an active cloak and normal primary-weapon victory")
		elif campaign.sector == "xylo":
			_check(flight.missiles_launched > 0, "Leviathan benchmark includes real biological projectile attacks and final destruction")
		elif campaign.sector == "ignis":
			_check(automation_saw_sweep, "Boss benchmark includes a charged, active thermal sweep and final destruction")
		_finish_automation()

func _run_launch_benchmark() -> void:
	if mode == Mode.SAVE_ERROR or mode == Mode.MARKET or automation_time > 100:
		_check(false, "Launch validation reached a save error, ejection, or timeout")
		_finish_automation()
		return
	if automation_stage == 0 and automation_time > 1:
		automation_stage = 1
		_new_campaign(automation_sector)
	if mode == Mode.TRANSITION and not sequence.is_empty():
		_capture_launch_moments()
	elif mode == Mode.FLIGHT:
		_automated_aim()
		if flight.elapsed >= 5:
			_check(campaign.phase == "ground" and sequence_log.has("hyperspace") and sequence_log.has("planet_descent") and launch_approach == null, "Normal-speed launch reaches active ground combat through hyperspace and descent")
			_check(largest_phase_jump < 0.25 and largest_phase_turn < 0.02 and retired_world == null, "Launch handoff preserves camera continuity and retires only distant scenery")
			_finish_automation()

func _capture_launch_moments() -> void:
	if screenshot_directory.is_empty():
		return
	if sequence == "planet_descent" and sequence_time > 2.0 and not capture_marks.has("launch-orbit-view"):
		capture_marks["launch-orbit-view"] = true
		_capture("launch-orbit-view.png")
	var mark: String = sequence
	var moment: float = 1.1
	if sequence == "hyperspace":
		moment = LaunchApproach.HYPERSPACE_DURATION * 0.5
	elif sequence == "planet_descent":
		moment = FlightDirector.DESCENT_DURATION - 1.0
	if sequence_time > moment and not capture_marks.has("launch-" + mark):
		capture_marks["launch-" + mark] = true
		_capture("launch-" + mark + ".png")

func _run_mission_automation() -> void:
	if mode == Mode.SAVE_ERROR or automation_time > 1500.0:
		_check(false, "Mission validation reached a save error or timeout")
		_finish_automation()
		return
	if automation_stage == 0 and automation_time > 1.0:
		automation_stage = 1
		Engine.time_scale = 1.0 if automation_realtime else 4.0
		_new_campaign(automation_sector)
	if mode == Mode.FLIGHT:
		_automated_aim()
		if ground_branch != null and campaign.phase == "ground" and ground_branch.route.completed:
			capture_marks["route-completed"] = true
		if is_campaign and flight.elapsed > 12.0 and not capture_marks.has(campaign.phase):
			capture_marks[campaign.phase] = true
			_capture("action-" + campaign.phase + ".png")
		if is_campaign and campaign.phase.ends_with("_boss") and flight.elapsed > 20.0 and not capture_marks.has("close-" + campaign.phase):
			capture_marks["close-" + campaign.phase] = true
			_capture("close-" + campaign.phase + ".png")
	if mode == Mode.TRANSITION and TRANSIT_LEGS.has(sequence) and sequence_time > minf(1.1, TRANSIT_LEGS[sequence] * 0.5) and not capture_marks.has(sequence):
		capture_marks[sequence] = true
		_capture("transit-" + sequence + ".png")
	if launch_approach != null:
		_capture_launch_moments()
	if mode == Mode.TRANSITION and sequence == "belt_transfer" and sequence_time > FlightDirector.BELT_TRANSFER_DURATION - 1.0 and not capture_marks.has("belt-near"):
		capture_marks["belt-near"] = true
		_capture("belt-pullup-near.png")
	if mode == Mode.TRANSITION and sequence == "belt_climb":
		for moment in [4.0, 8.0]:
			var mark: String = "belt-climb-%d" % int(moment)
			if sequence_time >= moment and not capture_marks.has(mark):
				capture_marks[mark] = true
				_capture(mark + ".png")
	if automation_stage == 1 and mode == Mode.MARKET:
		_check(campaign.last_result == "completed" and campaign.sector == automation_sector, "Full %s operation completed without invincibility" % SectorCatalog.name_for(automation_sector))
		print("FROST_COMPARISON sector=%s slowdown=%s events=%d hull_damage=%.1f elapsed=%.2f" % [automation_sector, not automation_frost_damage_only, automation_frost_events, automation_hull_damage, automation_time])
		_check(campaign.primary_level == automation_primary and campaign.stats["hits"] <= campaign.stats["shots"], "The full mission retains its requested primary and valid accuracy accounting")
		_check(capture_marks.has("route-completed") == automation_hazard, "The full mission follows its requested safe/hazard route")
		_check(campaign.stats["bosses"] == 2, "Both mandatory bosses defeated")
		_check(campaign.best_streak >= 10 and campaign.combat_score > 0, "Live combat earns the 4x streak tier and persistent score")
		_check(flight.evasions > 0, "Automatic test pilot uses the player's Shift maneuver")
		_check(campaign.stats["radars"] > 0 and campaign.stats["webs"] > 0 and campaign.stats["guardians" if campaign.sector == "xylo" else "pirates"] > 0, "Full mission completes radar suppression, tripwire disarm, and its optional guardian/pirate bounty")
		_check(campaign.debrief["shots"] > 0 and campaign.debrief["completion"] == 0 and campaign.cleared_sectors.has(campaign.sector), "Docking records marksmanship and sector completion without a repeatable completion bonus")
		print("MISSION_OBJECTIVES radars=%d webs=%d pirates=%d debrief=%s" % [campaign.stats["radars"], campaign.stats["webs"], campaign.stats["pirates"], JSON.stringify(campaign.debrief)])
		print("MISSION_TACTICS evasions=%d deflections=%d best_streak=%d combo_bonus=%d score=%d shield_blocks=%d" % [flight.evasions, flight.deflections, campaign.best_streak, campaign.combo_bonus_credits, campaign.combat_score, blocked_primary_hits])
		_check(docked and station.to_local(director.frame.origin).z < 0.0, "The ship docks inside the station hangar")
		_check(hangar_observation and hud.station_tab == "hangar" and hangar_cam_preset == 0,
			"Docking opens the hangar overview before shopping")
		_check(sequence_log.has("ascent") and sequence_log.has("docking"), "Mission includes continuous ascent and automatic docking")
		_check(largest_phase_jump < 0.25 and largest_phase_turn < 0.02, "Phase boundaries preserve the pilot's position and orientation")
		print("PHASE_CONTINUITY max_jump_m=", largest_phase_jump, " max_turn_rad=", largest_phase_turn)
		_check(campaign.hull == campaign.hull_capacity() and campaign.shields == campaign.shield_capacity(), "Market repairs hull and shields for free")
		if campaign.last_result != "completed":
			_finish_automation()
			return
		automation_stage = 2
		await _capture("hangar-overview.png")
		_on_station_tab_requested("market")
		await _capture("market.png")
		var catalog_budget: int = 4080
		if campaign.credits < catalog_budget:
			print("AUTOMATION_FIXTURE: adding ", catalog_budget - campaign.credits, " credits for full catalog checks after the earned-reward playthrough")
			campaign.reward(catalog_budget - campaign.credits)
		_market_purchase("hawk")
		if campaign.primary_level == 0:
			_market_purchase("primary")
		_market_purchase("secondary")
		_check(campaign.ship == "hawk" and campaign.primary_level == maxi(1, automation_primary) and campaign.secondary, "Market purchases change the saved loadout without discarding an advanced primary")
		_check(cockpit_skin == "hawk", "Hull purchase selects the interceptor cockpit without moving its instruments")
		_check(gun_level_displayed == campaign.primary_level, "The retained or purchased primary selects its matching gun artwork")
		await _capture("gun-after-hull-swap.png")
		if campaign.primary_level < 2:
			_market_purchase("primary")
		_check(campaign.primary_level == 2 and gun_level_displayed == 2, "The final primary tier equips the tachyon cannon and its visible barrels")
		_market_purchase("cooling")
		_check(campaign.heat_sink_level == 1, "Cooling-vent purchase is applied and saved")
		_market_purchase("tractor")
		_check(campaign.tractor, "Tractor-beam purchase is applied and saved")
		_market_purchase("armor")
		_check(campaign.hull_armor_level == 1 and campaign.hull == campaign.hull_capacity(), "Hull plating purchase increases and saves usable hull")
		_market_purchase("swarm")
		_market_purchase("emp")
		_market_purchase("countermeasures")
		_select_secondary("swarm")
		_check(campaign.swarm_launcher and campaign.emp_launcher and campaign.selected_secondary == "swarm" and campaign.ammo <= int(CampaignState.SHIPS[campaign.ship]["ammo"]), "New secondary stations are purchased and selected without expanding the shared bay")
		_check(campaign.countermeasures and campaign.flares == CampaignState.FLARE_CAPACITY, "Countermeasure pod is purchased with its separate flare inventory")
		await _capture("gun-tier-2.png")
		var loaded := CampaignStore.new(store.path)
		_check(loaded.load_game() == OK and loaded.state.to_dict() == campaign.to_dict(), "Market checkpoint reloads exactly")
		_depart_market("cryo" if campaign.sector == "ignis" else "ignis")
	elif automation_stage == 2 and mode == Mode.FLIGHT and flight.elapsed > 0.3:
		automation_stage = 3
		var before: int = flight.ammo
		fire_secondary()
		_check(flight.ammo == before - 2 and torpedoes.size() == 3, "Purchased swarm fires three guided rockets for two shared units")
	elif automation_stage == 3 and mode == Mode.FLIGHT and flight.secondary_cooldown <= 0.0:
		automation_stage = 4
		pause_flight()
		_select_secondary("emp")
		resume_flight()
		var before: int = flight.ammo
		fire_secondary()
		_check(flight.ammo == before - 3 and not emp_pulses.is_empty(), "Paused switching equips EMP and consumes three shared units (station=%s, ammo=%d->%d)" % [campaign.selected_secondary, before, flight.ammo])
	elif automation_stage == 4 and mode == Mode.FLIGHT and flight.secondary_cooldown <= 0.0:
		automation_stage = 5
		print("AUTOMATION_FIXTURE: nearby hostile missile for the purchased countermeasure pod")
		_launch_missile(camera.to_global(Vector3(0, 0, -60)), camera.global_basis.z)
		var flare_before: int = campaign.flares
		var ordnance_before: int = flight.ammo
		var countermeasure_key := InputEventKey.new()
		countermeasure_key.physical_keycode = KEY_C
		countermeasure_key.pressed = true
		_unhandled_input(countermeasure_key)
		_check(campaign.flares == flare_before - 1 and flight.ammo == ordnance_before and not flare_clouds.is_empty(), "Purchased countermeasures deploy through C without using weapon ordnance")
		pause_flight()
		_select_secondary("concussion")
		resume_flight()
		var before: int = flight.ammo
		fire_secondary()
		_check(flight.ammo == before - 1 and not torpedoes.is_empty(), "The original concussion station still fires for one shared unit")
		campaign.credits = 0
		campaign.assisted = true
		flight.hull = 0.0
	elif automation_stage == 5 and mode == Mode.MARKET:
		automation_stage = 6
		_check(campaign.ship.is_empty() and campaign.primary_level == 0 and campaign.ammo == 0 and campaign.heat_sink_level == 0 and campaign.hull_armor_level == 0 and not campaign.tractor and not campaign.swarm_launcher and not campaign.emp_launcher and not campaign.countermeasures and campaign.flares == 0, "Ejection removes ship, weapon stations, flare pod and all charges")
		_market_purchase("emergency")
		_check(campaign.ship == "emergency" and campaign.credits == 0, "No-money pilot receives a free emergency ship")
		_check(cockpit_skin == "emergency", "Emergency replacement selects the Rescue Skiff cockpit")
		print("MISSION_PHASE_LOG ", phase_log)
		_finish_automation()

func _run_campaign_automation() -> void:
	if mode == Mode.SAVE_ERROR or automation_time > 6000:
		_check(false, "Campaign playtest reached a save error or timeout")
		_finish_automation()
		return
	if automation_stage == 0 and automation_time > 1:
		automation_stage = 1
		Engine.time_scale = 1.0 if automation_realtime else 4.0
		_new_campaign("ignis")
	if mode == Mode.FLIGHT:
		# During ground flight, a wide sweep of the reticle can steer the
		# ship into scenery. Strafe independently within the main lane.
		if campaign.phase.begins_with("ground") and not automation_hazard:
			var stick := sin(flight.elapsed * 1.4) * 0.20
			if surface_events.warning():
				var obstacle := camera.to_local(surface_events.effect.global_position)
				stick = 0.29 if obstacle.x < 0.0 else -0.29
			Input.action_press("strafe_left", maxf(0.0, -stick))
			Input.action_press("strafe_right", maxf(0.0, stick))
			Input.action_press("strafe_up", 0.38)
		else:
			Input.action_release("strafe_left")
			Input.action_release("strafe_right")
			Input.action_release("strafe_up")
		_automated_aim()
	if automation_stage == 1 and mode == Mode.MARKET:
		if campaign.last_result != "completed":
			_check(false, "Campaign pilot must finish each planet without invincibility or replacement")
			_finish_automation()
			return
		print("CAMPAIGN_PLANET_COMPLETE sector=", campaign.sector, " tour=", campaign.tour, " totals=", JSON.stringify(campaign.tour_totals()))
		for sector in SectorCatalog.AVAILABLE:
			if not campaign.cleared_sectors.has(sector):
				_depart_market(sector)
				break
	elif automation_stage == 1 and mode == Mode.CAMPAIGN_COMPLETE:
		automation_stage = 2
		var result: Dictionary = campaign.tour_result.duplicate(true)
		var frozen: Dictionary = campaign.to_dict()
		_check(result["totals"]["sorties"] == SectorCatalog.AVAILABLE.size() and result["totals"]["bosses"] == SectorCatalog.AVAILABLE.size() * 2 and not god_mode and not one_hit_kill, "Every actual planet loop and its two bosses complete without invincibility or instant kills")
		_check(is_equal_approx(result["totals"]["hull_damage"], automation_hull_damage), "Final hull damage equals actual damage observed throughout all six flights")
		_check(largest_phase_jump < 0.25 and largest_phase_turn < 0.02, "All campaign phase handoffs remain continuous")
		print("CAMPAIGN_FINAL_RESULT ", JSON.stringify(result))
		await _capture("campaign-debrief.png")
		_show_rank_rules()
		await _capture("campaign-rank-rules.png")
		_show_campaign_result()
		_confirm_next_tour()
		await _capture("campaign-continue-confirmation.png")
		_show_campaign_result()
		_retire_campaign()
		_check(mode == Mode.TITLE and hud.can_resume, "Exported retirement records the result while keeping Continue Saved Operation available")
		await _capture("campaign-retired-title.png")
		_continue_campaign()
		_check(campaign.to_dict() == frozen and mode == Mode.CAMPAIGN_COMPLETE, "Retired campaign resumes its exact frozen result, loadout and wallet")
		_show_hall_of_fame(true)
		await _capture("campaign-hall-assisted.png")
		var hall: HallOfFameStore = _hall_store()
		_check(hall.load_records() == OK and hall.ranked(true).size() == 1 and hall.ranked(false).is_empty(), "Automated campaign is recorded only in the assisted Hall of Fame")
		_show_campaign_result()
		_begin_next_tour()
		_check(mode == Mode.MARKET and campaign.tour == automation_tour + 1 and campaign.cleared_sectors.is_empty() and campaign.tour_result.is_empty(), "Continue starts exactly one new tour and resets all six clears")
		_check(campaign.totals() == result["lifetime"] and campaign.tour_totals()["combat_score"] == 0 and campaign.tour_totals()["hull_damage"] == 0 and campaign.credits == result["loadout"]["credits"], "New tour preserves lifetime statistics and credits without carrying old tour scores")
		_check(hall.load_records() == OK and hall.records.size() == 1, "Continue after retirement does not duplicate the same tour record")
		var next: Dictionary = campaign.to_dict()
		show_title()
		_continue_campaign()
		_check(campaign.to_dict() == next and mode == Mode.MARKET, "Next-tour market reloads exactly from its on-disk checkpoint")
		await _capture("campaign-next-tour-market.png")
		_depart_market("cryo")
	elif automation_stage == 2 and mode == Mode.FLIGHT and campaign.phase == "ground" and flight.elapsed > 0.2:
		automation_stage = 3
		var checked: bool = false
		for target in targets:
			if target is EnemyFighter:
				checked = target.health_scale == campaign.health_multiplier()
				break
		_check(checked and campaign.health_multiplier() <= 2.0, "Next-tour departure constructs enemies at the correct capped health")
		_finish_automation()

func _capture(filename: String) -> void:
	if screenshot_directory.is_empty() or DisplayServer.get_name() == "headless":
		return
	await RenderingServer.frame_post_draw
	var error: Error = get_viewport().get_texture().get_image().save_png(screenshot_directory.path_join(filename))
	if error != OK:
		push_error("Screenshot failed: " + error_string(error))
		automation_failures += 1

func _check(condition: bool, description: String) -> void:
	if condition:
		print("PASS: ", description)
	else:
		push_error("FAIL: " + description)
		automation_failures += 1

func _finish_automation() -> void:
	var benchmark: bool = automation in ["--benchmark", "--belt-benchmark", "--orbit-benchmark", "--boss-benchmark", "--entry-benchmark", "--launch-benchmark", "--branch-benchmark", "--ground-benchmark"]
	var training_benchmark: bool = automation == "--benchmark"
	if automation_music:
		_check(music.enabled() and automation_music_peak > -65 and AudioServer.is_bus_mute(0), "Validation played real ambient music during gameplay while keeping master output muted")
		print("MUSIC_GAMEPLAY_PEAK_DB=", automation_music_peak)
	automation = ""
	Input.action_release("primary")
	if profile_frames:
		slow_frames.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["wall"] > b["wall"])
		for sample in slow_frames.slice(0, 12):
			print("SLOW_FRAME ", JSON.stringify(sample))
	telemetry.sort()
	if benchmark:
		_check(telemetry.size() > 500, "Benchmark captured enough actual rendered frames")
	if not telemetry.is_empty():
		var total: float = 0.0
		for sample in telemetry:
			total += sample
		print("FRAME_TIMES_MS samples=%d mean=%.2f p95=%.2f p99=%.2f max=%.2f" % [telemetry.size(), total / telemetry.size(), telemetry[int(telemetry.size() * 0.95)], telemetry[int(telemetry.size() * 0.99)], telemetry.back()])
		if benchmark:
			_check(minimum_render_size.x >= 1920 and minimum_render_size.y >= 1080, "Benchmark used a full 1920x1080 output (minimum observed: %dx%d)" % [int(minimum_render_size.x), int(minimum_render_size.y)])
			_check(telemetry[int(telemetry.size() * 0.99)] <= 1000.0 / 30.0, "99th-percentile frame time meets the 30 FPS minimum budget")
	if training_benchmark:
		_check(flight.complete() and is_equal_approx(flight.elapsed, FlightState.DURATION), "Entire 75-second course completes")
		_check(flight.destroyed > 0 and flight.hits <= flight.shots, "Full-course combat records valid hits")
		_check(flight.missiles_launched > 0, "Ground turrets fire missiles during the course")
	print("FLIGHT_RESULT shots=%d hits=%d destroyed=%d impacts=%d elapsed=%.3f" % [flight.shots, flight.hits, flight.destroyed, flight.impacts, flight.elapsed])
	print("GROUND_COMBAT launched=%d intercepted=%d missile_hits=%d turrets_destroyed=%d" % [flight.missiles_launched, flight.interceptions, flight.missile_hits, flight.turrets_destroyed])
	print("PILOT_SYSTEMS power=%s heat=%.2f overheats=%d cooling=%d" % [flight.power_mode, flight.heat, flight.overheat_events, flight.heat_sink_level])
	print("TACTICS evasions=%d deflections=%d shield_blocks=%d gunship_stuns=%d" % [flight.evasions, flight.deflections, blocked_primary_hits, stunned_gunships])
	print("AUTOMATION_FAILURES=", automation_failures)
	# Fixed-FPS runs can dock and exit between two audio mixes. Let the
	# audio thread release the final engine and docking streams first.
	if sound.playback_enabled:
		set_process(false)
		set_physics_process(false)
		sound.stop_all()
		var drain_until := Time.get_ticks_msec() + 100
		while Time.get_ticks_msec() < drain_until:
			await get_tree().process_frame
	get_tree().quit(automation_failures)

func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("sector_key", STUDIO_KEY)
	RenderingServer.global_shader_parameter_set("sector_ambient", Vector3.ONE)
	RenderingServer.global_shader_parameter_set("ground_motion", 1.0)
	RenderingServer.global_shader_parameter_set("ground_time", 0.0)
	_set_pointer(false)
