shader_type spatial;
render_mode cull_disabled, unshaded, blend_mix, depth_draw_never;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
uniform sampler2D geology : repeat_enable, filter_linear_mipmap;
uniform bool volcanic = false;
uniform float age = 0.0;
uniform float effect_opacity = 1.0;
varying vec3 local;
varying vec3 face;

void vertex() {
	local = VERTEX;
	face = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	vec2 bed = local.xz;
	vec3 mineral = texture(geology, bed * 0.147).rgb;
	float grain = texture(geology, bed * 0.673 + mineral.r * 0.107).r;
	float strata = plume_noise(bed * 1.439);
	float grit = clamp(grain * 0.58 + mineral.r * 0.59 + (strata - 0.51) * 0.376, 0.0, 1.0);
	float sunlight = max(0.0, dot(normalize(face), normalize(sector_key)));
	float distance_to_rim = UV.x + (mineral.b - 0.5) * 0.109;
	float bowl = 1.0 - smoothstep(0.236, 0.497, distance_to_rim + (strata - 0.5) * 0.123);
	float crest = smoothstep(0.145, 0.893, UV.y + 0.319 * mineral.b);
	float edge = 1.0 - smoothstep(0.561, 0.997, distance_to_rim + (grit - 0.5) * 0.183);
	float light = 0.72 + 0.49 * sunlight;
	vec3 interior;
	vec3 ridge;
	vec3 heat = vec3(0.0);
	if (volcanic) {
		interior = mix(vec3(0.063, 0.05, 0.053), vec3(0.25, 0.138, 0.109), grit);
		ridge = mix(vec3(0.197, 0.152, 0.137), vec3(0.469, 0.323, 0.242), crest);
		float pocket = smoothstep(0.24, 0.74, mineral.g + 0.25 * grit);
		float stream = 1.0 - smoothstep(0.008, 0.054, abs(strata + 0.21 * mineral.r - 0.612));
		float exposed = (0.84 * pocket + 0.42 * stream) * (0.46 + 0.71 * grain) * bowl;
		heat = vec3(0.914, 0.287, 0.043) * exposed * exp(-age * 0.72);
	} else {
		interior = mix(vec3(0.113, 0.082, 0.071), vec3(0.372, 0.23, 0.142), grit);
		ridge = mix(vec3(0.431, 0.292, 0.202), vec3(0.831, 0.629, 0.423), crest);
	}
	vec3 pigment = mix(ridge, interior, bowl) * (0.618 + 0.67 * grit);
	vec3 shade = pigment * sector_ambient * light + heat;
	ALBEDO = palette_to_output(shade);
	ALPHA = edge * effect_opacity;
}
