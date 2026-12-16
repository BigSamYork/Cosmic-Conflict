shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, depth_draw_opaque;

// The single-pass surface retains the two broadest ripple bands on Low.
// They match the distant parts of the reflective and arrival surfaces.
#include "storm_water_surface.gdshaderinc"
