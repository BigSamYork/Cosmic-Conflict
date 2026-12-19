shader_type spatial;
// The fleet occupies one surface per mesh. COLOR.rgb holds linear pigment
// with baked cavity shading, except on glazing, lights and engine flow.
// UV.x selects the finish from tools/fleet/build_fleet.py. At 0.205 the
// thin membrane requires chitin or living_shell to enable transmission.
// UV.y carries local flow or pose coordinates for the relevant finish.
instance uniform bool parked = false;
instance uniform bool weathered = false;
instance uniform bool living_shell = false;
instance uniform bool chitin = false;
instance uniform bool terminal = false;
instance uniform bool cardiac_sealed = false;
const bool battle_scarred = true;
const float hull_damage_level = 0.0;
instance uniform vec4 hull_detail_transform = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec4 nav_tint : source_color = vec4(0.0);
instance uniform vec2 unveil = vec2(0.0);
instance uniform vec2 leviathan_motion = vec2(0.0);
instance uniform vec4 yard_finish = vec4(0.0);
instance uniform bool port_exterior = false;
uniform sampler2D port_plate_map : repeat_enable, filter_linear_mipmap;

#define FLEET_MOTION
#include "hull_finish.gdshaderinc"
