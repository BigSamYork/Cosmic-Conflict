extends ColorRect

# The interference lives behind the instruments. Its clock is owned by the
# scene so a paused game cannot resume halfway through a sound or animation.
const LENS := preload("res://shaders/relay_lens.gdshader")
const PRINT := preload("res://shaders/cabin_print.gdshader")
const KNOCK := preload("res://assets/sfx/inside_knock.wav")
const SHUTTER := preload("res://assets/sfx/shutter_lock.wav")

var player := AudioStreamPlayer.new()
var ink := ShaderMaterial.new()
var running := false
var age := 0.0
var score_gain := 1.0
var sounded := false
var audible := false
var duration := 0.0

func _ready() -> void:
	name = "SignalInterference"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	material = ink
	add_child(player)
	hide()

func intercept(id: String, seconds: float, sound_on: bool) -> void:
	# Only selected transmissions break through. Land the impact just after
	# the last word, even when a line is rerecorded with a different cadence.
	match id:
		"beacon":
			_begin(false, seconds - 1.12, Vector2(0.52, 0.43), 0.55, sound_on)
		"ignis_ground_arrival", "vespera_orbit_arrival":
			_begin(false, seconds - 0.52, Vector2(0.29, 0.43), 0.41, sound_on)
		"thalassa_orbit_arrival", "cryo_ground_arrival":
			_begin(true, seconds - 0.14, Vector2(0.71, 0.44), 0.55, sound_on)

func _begin(hand: bool, delay: float, center: Vector2, extent: float, sound_on: bool) -> void:
	cancel()
	ink.shader = PRINT if hand else LENS
	player.stream = KNOCK if hand else SHUTTER
	player.volume_db = -10.0 if hand else -13.0
	duration = player.stream.get_length()
	anchor_left = center.x
	anchor_right = center.x
	anchor_top = center.y
	anchor_bottom = center.y
	var half := get_viewport_rect().size.y * extent * 0.5
	offset_left = -half
	offset_right = half
	offset_top = -half
	offset_bottom = half
	age = -maxf(0.0, delay)
	audible = sound_on
	sounded = false
	running = true

func advance(delta: float, paused: bool) -> void:
	if not running:
		return
	if player.stream_paused != paused:
		player.stream_paused = paused
	if paused:
		hide()
		return
	age += delta
	if age >= duration:
		cancel()
		return
	score_gain = 1.0 - 0.93 * smoothstep(-0.4, 0.0, age) * (1.0 - smoothstep(0.83, duration, age))
	if age < 0.0:
		return
	if not sounded:
		sounded = true
		if audible and DisplayServer.get_name() != "headless":
			player.play(age)
	ink.set_shader_parameter("age", age)
	show()

func cancel() -> void:
	player.stop()
	player.stream_paused = false
	score_gain = 1.0
	running = false
	hide()
