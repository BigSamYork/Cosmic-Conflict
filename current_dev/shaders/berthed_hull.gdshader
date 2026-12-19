shader_type spatial;
// Fixed states for a full deck of parked and stripped hulls. Keep the shared
// instance buffer available to ships in flight, especially on Compatibility.
uniform bool parked = true;
uniform bool weathered = false;
const bool living_shell = false;
const bool chitin = false;
const bool terminal = false;
const bool cardiac_sealed = false;
const bool battle_scarred = true;
uniform float hull_damage_level : hint_range(0.0, 1.0) = 0.0;
uniform vec4 hull_detail_transform = vec4(0.0, 0.0, 0.0, 1.0);
uniform vec4 nav_tint : source_color = vec4(0.0);
const vec2 unveil = vec2(0.0);

#define BERTH_FINISH
uniform mat4 bay_from_world = mat4(1.0);
uniform vec3 bridge_z;
varying vec3 fixture_point;
uniform vec4 seat_crown;
uniform vec4 hood_edge;
uniform vec2 cabin_size;
#include "parked_cabin.gdshaderinc"
#include "hull_finish.gdshaderinc"
