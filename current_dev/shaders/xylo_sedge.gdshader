shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, shadows_disabled;
global uniform vec3 sector_ambient;
global uniform float ground_time;
global uniform float ground_motion;
uniform float effect_opacity = 1.0;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"

varying vec3 blade_color;

void vertex() {
	vec2 bank = INSTANCE_CUSTOM.xy;
	vec2 heading = INSTANCE_CUSTOM.zw;
	float phase = UV.x * 6.283185;
	float bend = UV.y * UV.y * clamp(VERTEX.y * 0.70, 0.0, 1.35);
	float gust = sin(dot(bank, vec2(0.093, 0.057)) - ground_time * 1.66);
	float flutter = sin(dot(bank, vec2(-0.10, 0.18)) + ground_time * 3.1 + phase);
	vec2 wind = vec2(0.91, 0.41);
	vec2 local_wind = vec2(dot(wind, vec2(heading.x, -heading.y)), dot(wind, heading.yx));
	float lean = (0.09 + ground_motion * (gust * 0.42 + flutter * 0.14)) * bend;
	VERTEX.xz += local_wind * lean;
	VERTEX.y -= abs(lean) * bend * 0.22;
	// Stagger the disappearing tips so whole beds never pop at once.
	float distance_to_tuft = length(MODELVIEW_MATRIX[3].xyz);
	float thin = smoothstep(94.0 + 24.0 * UV.x, 163.0 + 12.0 * UV.x, distance_to_tuft);
	VERTEX.y = mix(VERTEX.y, -0.06, thin);
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
	blade_color = palette_to_output(COLOR.rgb);
}

void fragment() {
	highp vec3 facet = cross(dFdx(VERTEX), dFdy(VERTEX));
	highp vec3 n = facet * inversesqrt(max(dot(facet, facet), 1e-16));
	NORMAL = faceforward(n, -VIEW, n);
	vec3 sun = mat3(VIEW_MATRIX) * normalize(vec3(-0.46, 0.81, 0.36));
	float key = dot(NORMAL, sun);
	float translucency = max(-key, 0.0) * UV.y;
	float edge = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	if (effect_opacity < 1.0 && effect_opacity <= arrival_coverage_sample(FRAGCOORD.xy)) { discard; }
	vec3 fill = blade_color * (0.53 + 0.47 * max(key, 0.0));
	fill += blade_color * vec3(0.34, 0.60, 0.16) * translucency;
	fill += palette_to_output(vec3(0.085, 0.145, 0.05)) * edge * edge * UV.y;
	ALBEDO = blade_color * 0.66;
	EMISSION = fill * sector_ambient;
	ROUGHNESS = mix(0.87, 0.56, UV.y);
	SPECULAR = 0.16;
}
