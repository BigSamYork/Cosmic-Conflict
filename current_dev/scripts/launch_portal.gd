class_name LaunchPortal
extends Node3D

## Elevated launch tunnel on the hangar's aft wall (tools/fleet/build_v1029_launch_portal.py). Departing ships
## wait inside behind two sliding blast-door leaves; the leaves part, the ship flies out down the launch lane,
## and the door closes behind it. Amber beacons pulse whenever the leaves are moving.

const LANE_X := 7.2
const LANE_Y := 6.2
const DOOR_Z := -127.8         # door plane (station z); the tunnel runs back to the aft wall at z = -146
const HALF_W := 9.0            # aperture half extents
const HALF_H := 4.5
const TUNNEL_DEPTH := 18.2
const LEAF_W := 9.6
const LEAF_Z := 1.4

var leaves: Array[Node3D] = []
var beacons: Array[OmniLight3D] = []
var tunnel_light: OmniLight3D
var open_amount := 0.0

func build() -> void:
	name = "AftLaunchPortal"
	position = Vector3(LANE_X, LANE_Y, DOOR_Z)
	add_child(FleetArt.model("hangar_launch_portal", "ground"))
	for side: float in [1.0, -1.0]:
		var leaf := FleetArt.model("hangar_launch_door_leaf", "ground")
		leaf.name = "DoorLeaf_R" if side > 0.0 else "DoorLeaf_L"
		leaf.basis = Basis(Vector3.UP, 0.0 if side > 0.0 else PI)
		add_child(leaf)
		leaves.append(leaf)
		var beacon := OmniLight3D.new()
		beacon.position = Vector3(side * (HALF_W + 1.0), HALF_H + 2.9, 0.9)
		beacon.light_color = Color("#ffb14a")
		beacon.light_energy = 0.0
		beacon.omni_range = 16.0
		beacon.shadow_enabled = false
		add_child(beacon)
		beacons.append(beacon)
	tunnel_light = OmniLight3D.new()
	tunnel_light.position = Vector3(0.0, HALF_H - 1.0, -TUNNEL_DEPTH * 0.5)
	tunnel_light.light_color = Color("#dff4ff")
	tunnel_light.light_energy = 2.4
	tunnel_light.omni_range = 22.0
	tunnel_light.shadow_enabled = false
	add_child(tunnel_light)
	set_open(0.0, 0.0, false)

## Door open amount 0..1; `moving` pulses the warning beacons.
func set_open(amount: float, age: float, moving: bool) -> void:
	open_amount = clampf(amount, 0.0, 1.0)
	var x := lerpf(-0.1, LEAF_W - 0.1, smoothstep(0.0, 1.0, open_amount))
	leaves[0].position = Vector3(x, 0.0, LEAF_Z)
	leaves[1].position = Vector3(-x, 0.0, LEAF_Z)
	for b in beacons:
		b.light_energy = (1.2 + 1.6 * maxf(0.0, sin(age * 9.0))) if moving else 0.0

## Clear half-width of the aperture at an open amount (the leaves overlap 0.1m when closed).
static func clear_half_width(amount: float) -> float:
	return clampf(lerpf(-0.1, LEAF_W - 0.1, smoothstep(0.0, 1.0, clampf(amount, 0.0, 1.0))), 0.0, HALF_W)
