shader_type spatial;
// Fixed states for a full deck of parked and stripped hulls. Keep the shared
// instance buffer available to ships in flight, especially on Compatibility.
const bool parked = true;
uniform bool weathered = false;
const bool living_shell = false;
const bool chitin = false;
const bool terminal = false;
const bool cardiac_sealed = false;
const bool battle_scarred = true;
uniform vec4 hull_detail_transform = vec4(0.0, 0.0, 0.0, 1.0);
const vec4 nav_tint = vec4(0.0);
const vec2 unveil = vec2(0.0);

#include "hull_finish.gdshaderinc"
