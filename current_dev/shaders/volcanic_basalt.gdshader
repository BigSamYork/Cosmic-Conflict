shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, cull_disabled;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

global uniform vec3 sector_key;
global uniform vec3 sector_ambient;
global uniform float graphics_tier;
uniform float effect_opacity = 1.0;
uniform bool airborne = false;
varying vec3 local;
varying vec3 face;
varying flat float seed;

void vertex() {
	seed = fract(float(INSTANCE_ID) * 0.618);
	if (airborne) {
		VERTEX.xz += vec2(0.15 * VERTEX.y, -0.13 * VERTEX.x) * (seed - 0.5);
	}
	face = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	local = VERTEX;
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	float fade = effect_opacity * (airborne ? COLOR.a : 1.0);
	if (fade < 0.998 && arrival_coverage_sample(FRAGCOORD.xy) > fade) {
		discard;
	}
	vec2 bed = local.xz + vec2(-0.427, 0.751) * local.y;
	float folds = plume_noise(bed * 2.74);
	float lump = plume_noise(bed * 5.32 + 1.17 * folds);
	float fleck = 0.5;
	if (graphics_tier > 0.5) {
		float pixel = length(fwidth(bed));
		float groove = plume_noise(bed * 13.88 - lump);
		fleck = mix(0.5, plume_noise(bed * 42.0 + groove), 1.0 - smoothstep(0.022, 0.14, pixel));
		fleck = mix(fleck, groove, 0.41);
	}
	float seam = abs(0.634 * folds + 0.338 * lump + 0.13 * fleck - 0.537);
	float crack = 1.0 - smoothstep(0.014, 0.068, seam);
	float sun = max(0.0, dot(normalize(face), normalize(sector_key)));
	float shade = 0.292 + sun * 0.87 + 0.108 * face.y;
	float grit = (0.294 + 0.581 * lump + 0.577 * fleck) * (1.0 - 0.41 * crack);
	vec3 stone = mix(vec3(0.189, 0.165, 0.161), vec3(0.398, 0.341, 0.31), folds);
	float heat;
	if (airborne) {
		// A glowing fracture is exposed only on the broken end, leaving
		// an identifiable cooled and shaded outer face during the tumble.
		heat = smoothstep(0.12, 0.72, local.y - 0.73 * seed * local.x + 0.34 * crack);
	} else {
		float radius = length(local.xz);
		heat = (1.0 - smoothstep(0.36, 0.91, radius)) * (0.39 + 0.51 * crack);
		float rim = smoothstep(3.44, 4.82, radius + 0.24 * (lump - 0.51));
		stone = mix(stone, vec3(0.469, 0.414, 0.414), rim);
		stone *= 0.82 + 2.34 * COLOR.r;
		shade = mix(shade, 0.921, rim * 0.76);
	}
	vec3 color = stone * shade * grit * sector_ambient;
	color += vec3(0.849, 0.221, 0.047) * heat * (0.83 + 0.24 * fleck);
	EMISSION = palette_to_output(color);
	ALBEDO = palette_to_output(0.73 * stone * grit);
	ROUGHNESS = 0.91;
	SPECULAR = 0.071;
}
