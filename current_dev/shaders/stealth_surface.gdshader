shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_prepass_alpha;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"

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
	float scan = pow(0.5 + 0.5 * sin(local_position.y * 1.7 + local_position.z * 0.4 - phase_time * 7.0), 10.0);
	vec3 signal = palette_to_output(vec3(0.37, 0.82, 0.91));
	// Two trails of failed camouflage race inwards, leaving a dark
	// silhouette just before the ship regains its physical finish.
	vec3 p = local_position / half_span;
	float fold = abs(p.x) + 0.035 * sin(14.0 * p.z + 7.0 * p.y) - (1.16 - 1.2 * collapse);
	float rim = pow(1.0 - clamp(abs(dot(normalize(NORMAL), VIEW)),0.0,1.0), 3.0);
	float wake = smoothstep(-0.07,0.16,fold) * collapse;
	float tear = (1.0 - smoothstep(0.015,0.11,abs(fold))) * collapse;
	vec3 veil = mix(COLOR.rgb * hull_tint.rgb, signal, 0.25 + scan * 0.45);
	ALBEDO = mix(veil, palette_to_output(vec3(0.054,0.025,0.091)), wake);
	EMISSION = signal * (scan * 0.12 + rim * 0.18) + palette_to_output(vec3(1.0,0.26,0.13)) * tear;
	ALPHA = min(0.95, 0.18 + scan * 0.28 + 0.15 * rim + tear * 0.46 + wake * 0.43) * effect_opacity;
}
