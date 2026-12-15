shader_type spatial;

// Shared by hundreds of identical props and articulated limbs. They never
// change state independently, so they need no per-instance uniform slots.
const bool parked = false;
uniform bool weathered = true;
uniform bool living_shell = false;
uniform bool hive_background = false;
uniform bool chitin = false;
const bool terminal = false;
const bool cardiac_sealed = false;
const vec4 hull_detail_transform = vec4(0.0, 0.0, 0.0, 1.0);
const vec4 nav_tint = vec4(0.0);
const vec2 unveil = vec2(0.0, 1.0);

#define SCENERY_FINISH
#include "hull_finish.gdshaderinc"
