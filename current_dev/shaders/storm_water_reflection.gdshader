shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, depth_draw_always;

#include "screen_reflection.gdshaderinc"
#define RIG_REFLECTION
#include "storm_water_surface.gdshaderinc"
