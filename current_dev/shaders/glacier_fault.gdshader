shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "arrival_curve.gdshaderinc"
#include "palette.gdshaderinc"
#include "plume.gdshaderinc"

// The node's expanding footprint controls propagation. The fault vertices
// themselves must stay on the same sampled ground triangles for the whole event.
uniform float reach = 1.0;
uniform float effect_opacity = 1.0;
varying vec2 point;

void vertex() {
	point = VERTEX.xz;
	VERTEX.xz /= max(0.05, reach);
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	float n = plume_noise(point * 4.32);
	float grit = plume_noise(point * 9.83 + 0.61 * n);
	float progress = smoothstep(-0.041, 0.035, reach - UV.y + 0.028 * (n - 0.53));
	float edge = abs(UV.x + (grit - 0.5) * 0.28);
	float width = mix(0.18, 0.51, progress) + 0.15 * n;
	float aa = min(0.28, fwidth(UV.x) * 0.57);
	float cavity = 1.0 - smoothstep(width - 0.117 - aa, width + aa, edge);
	float lip = 1.0 - smoothstep(0.051, 0.16 + aa, abs(edge - width - 0.026));
	vec3 mineral = mix(vec3(0.047, 0.127, 0.202), vec3(0.341, 0.568, 0.66), grit);
	vec3 color = mix(mineral, mineral * vec3(0.24, 0.37, 0.49), cavity);
	color += vec3(0.482, 0.624, 0.642) * lip * (0.54 + 0.46 * n);
	ALBEDO = palette_to_output(color);
	ALPHA = progress * (1.0 - smoothstep(0.63, 1.0, edge)) * effect_opacity;
}
