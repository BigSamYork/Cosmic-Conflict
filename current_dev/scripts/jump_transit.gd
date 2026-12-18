extends ColorRect
## The destination and fuel debit have already been checkpointed. Jump
## animation owns no campaign state and can be interrupted by app shutdown.
signal arrived
const Console := preload("res://scripts/flight_console_theme.gd")
const Atlas := preload("res://scripts/star_atlas.gd")
var progress := 0.0
var duration := 2.35
var system_name := ""
var facts := ""
var sky := ShaderMaterial.new()
var reduce := false
var glass := Control.new()
var face := Console.typeface(.5)

func setup(source: int, destination: int, reserve: int, reduced: bool) -> void:
	reduce = reduced
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	sky.shader = preload("res://shaders/chart_sky.gdshader")
	material = sky
	system_name = Atlas.name_for(destination).to_upper()
	facts = "%s     /     %.2f LY     /     −%d FUEL     /     %d REMAINING" % [
		Atlas.name_for(source).to_upper(), Atlas.distance(source, destination), Atlas.fuel_for(source, destination), reserve]
	if reduce:
		duration = 1.1
	add_child(glass)
	glass.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	glass.draw.connect(_readout)

func _process(delta: float) -> void:
	progress = minf(1., progress + delta / duration)
	sky.set_shader_parameter("travel", progress if not reduce else .015)
	glass.queue_redraw()
	if progress >= 1.:
		set_process(false)
		arrived.emit()

func _readout() -> void:
	var center := size * .5
	var span := 640.
	var at := Vector2(0, size.y * .79)
	glass.draw_string(face, at, system_name, HORIZONTAL_ALIGNMENT_CENTER, size.x, 36, Console.PAPER)
	glass.draw_string(ThemeDB.fallback_font, at + Vector2(0, 52), facts, HORIZONTAL_ALIGNMENT_CENTER, size.x, 21, Console.ICE)
	var rect := Rect2(center.x - span*.5, at.y + 77., span, 3.)
	glass.draw_rect(rect, Console.LINE)
	rect.size.x *= progress
	glass.draw_rect(rect, Console.GOLD)
