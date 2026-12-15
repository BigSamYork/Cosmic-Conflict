shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

uniform vec4 hull_tint : source_color = vec4(1.0);
uniform float phase_time = 0.0;
uniform float half_span = 1.0;
uniform float collapse = 0.0;
uniform float effect_opacity : hint_range(0.0, 1.0) = 1.0;
varying vec3 local_position;

void vertex() {
	local_position = VERTEX;
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
	COLOR.rgb = palette_to_output(COLOR.rgb);
}

void fragment() {
	vec3 p = local_position / max(half_span, 0.001);
	vec2 uv = vec2(p.x + 0.72 * p.y, p.z - 1.13 * p.y);
	vec2 drift = phase_time * vec2(0.37, -0.28);
	float scatter = plume_noise(uv * 7.5 + drift);
	float grain = plume_noise(uv * 22.7 - drift + scatter * 1.9);
	float structure = 0.62 * scatter + 0.38 * grain;
	float facing = clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0);
	float rim = pow(1.0 - facing, 2.64);
	float flicker = smoothstep(0.31, 0.68, structure);
	float fractured = rim * (0.13 + 0.87 * flicker);
	// Two ragged, narrow fronts travel inwards. At the centre they hand
	// off to the short outward discharge on the restored physical hull.
	float front = abs(p.x) + 0.13 * (structure - 0.5) - 1.15 * (1.0 - collapse);
	float width = 0.022 + 0.42 * min(0.12, fwidth(front));
	float seam = exp(-abs(front) / width) * smoothstep(0.0, 0.18, collapse);
	float exposed = smoothstep(-0.02, 0.06, front) * collapse;
	vec3 cold = palette_to_output(vec3(0.36, 0.74, 0.85));
	vec3 warm = palette_to_output(vec3(1.0, 0.54, 0.26));
	vec3 finish = COLOR.rgb * hull_tint.rgb;
	vec3 veil = mix(palette_to_output(vec3(0.067, 0.103, 0.145)), cold, 0.07 + 0.73 * fractured);
	vec3 underlying = mix(veil, finish * (0.34 + 0.21 * facing), exposed);
	ALBEDO = mix(underlying, mix(warm, cold, rim), seam);
	float visibility = 0.039 + 0.10 * flicker + 0.37 * fractured + 0.38 * exposed + 0.51 * seam;
	ALPHA = min(0.90, visibility) * effect_opacity * (FRONT_FACING ? 1.0 : 0.11);
}
