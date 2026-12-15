shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, diffuse_lambert;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

global uniform vec3 sector_key;
global uniform vec3 sector_ambient;
uniform float effect_opacity = 1.0;
varying flat float seed;
varying vec3 local;
varying vec3 face;

void vertex() {
	seed = fract(0.71931 * float(INSTANCE_ID));
	VERTEX.x += 0.147 * seed * VERTEX.y;
	VERTEX.z -= (0.21 - 0.36 * seed) * VERTEX.x;
	local = VERTEX;
	mat3 frame = mat3(MODEL_MATRIX);
	vec3 scale2 = max(vec3(0.00000001), vec3(dot(frame[0], frame[0]), dot(frame[1], frame[1]), dot(frame[2], frame[2])));
	face = normalize(frame * (NORMAL / scale2));
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	if (effect_opacity < 0.998 && arrival_coverage_sample(FRAGCOORD.xy) > effect_opacity) {
		discard;
	}
	float sunlight = max(0.0, dot(normalize(sector_key), normalize(face)));
	vec2 point = local.xz + local.y * vec2(0.42, -0.73);
	float texture_grain = plume_noise(point * 5.63 + seed * 17.02);
	float chipped = smoothstep(0.07, 0.62, local.y + (texture_grain - 0.5) * 0.41 + 0.39 * seed * local.z);
	vec3 pigment = COLOR.rgb * (0.746 + 0.64 * texture_grain);
	vec3 heat = mix(vec3(0.919, 0.259, 0.048), vec3(1.0, 0.668, 0.339), seed);
	vec3 shade = pigment * (0.58 + 0.537 * sunlight) * sector_ambient;
	shade += heat * (0.136 + 0.91 * chipped) * COLOR.a;
	ALBEDO = palette_to_output(pigment) * 0.21;
	EMISSION = palette_to_output(highlight_rolloff(shade));
	ROUGHNESS = 0.87;
	SPECULAR = 0.16;
}
