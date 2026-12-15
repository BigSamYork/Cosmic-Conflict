shader_type spatial;
instance uniform bool parked = false;
instance uniform bool weathered = false;
instance uniform bool living_shell = false;
instance uniform bool chitin = false;
instance uniform bool terminal = false;
instance uniform bool cardiac_sealed = false;
const bool battle_scarred = true;
instance uniform vec4 hull_detail_transform = vec4(0.0, 0.0, 0.0, 1.0);
instance uniform vec4 nav_tint : source_color = vec4(0.0);
instance uniform vec2 unveil = vec2(0.0);

#include "hull_finish.gdshaderinc"
