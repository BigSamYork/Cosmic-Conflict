class_name CampaignMedal
extends Control

# Each of the eight dies is rendered at three times its largest display size.
const ATLAS := preload("res://assets/catalogue/campaign_medals.png")
const COLUMNS := 4
const SIZE := Vector2(150, 155)
const TILE := SIZE * 3.0

var rank: int = 0:
	set(value):
		rank = clampi(value, 0, CampaignHonors.MEDALS.size() - 1)
		queue_redraw()

func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func _tile() -> Rect2:
	var cell := Vector2(rank % COLUMNS, floori(float(rank) / COLUMNS))
	return Rect2(cell * TILE, TILE)

func _draw() -> void:
	var extent := SIZE * minf(1.0, minf(size.x / SIZE.x, size.y / SIZE.y))
	draw_texture_rect_region(ATLAS, Rect2((size - extent) * 0.5, extent), _tile())
