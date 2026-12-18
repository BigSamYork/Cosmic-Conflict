shader_type spatial;
global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
global uniform float ground_motion;
global uniform float graphics_tier;
render_mode cull_disabled, ambient_light_disabled;
#include "sea_swell.gdshaderinc"
#include "pursuit_shadow.gdshaderinc"
#include "tempest_wake.gdshaderinc"
#include "arrival_detail.gdshaderinc"

varying vec3 leaf_normal;
varying vec3 leaf_position;
varying float canopy_height;
varying float variation;

void vertex() {
	vec2 origin = INSTANCE_CUSTOM.xy;
	leaf_position = VERTEX;
	canopy_height = max(VERTEX.y, 0.0);
	variation = fract(dot(origin, vec2(0.7154, 0.1481)));
	// A branch shares its lateral drift with every leaf attached to it.
	// UV.y carries only the extra movement of a flexible blade or petal.
	float gust = sin(wave_time * 1.25 + origin.x * 0.13 + origin.y * 0.061);
	float flutter = sin(wave_time * 2.7 + VERTEX.x * 1.7 + VERTEX.z + origin.y * 0.094);
	float lean = min(canopy_height * canopy_height * 0.0016, 0.19);
	float tip = UV.y * UV.y * clamp(canopy_height, 0.0, 1.0);
	VERTEX.xz += ground_motion * (vec2(0.82, 0.52) * gust * lean + vec2(0.034, 0.021) * flutter * tip);
	if (INSTANCE_CUSTOM.z > 0.5) {
		vec3 gradient;
		vec3 swell = sea_swell(origin, gradient);
		if (graphics_tier > 1.5 && wake_drive.x > 0.0 && pursuit_shape.z > 0.0) {
			vec2 q = wake_frame(origin + swell.xz);
			if (q.y > -26.0 && q.y < 116.0 && abs(q.x) < 76.0) {
				swell.y += wake_lift(q);
			}
		}
		float heading = INSTANCE_CUSTOM.z - 1.0;
		float c = cos(heading);
		float s = sin(heading);
		swell.xz = mat2(vec2(c, s), vec2(-s, c)) * swell.xz;
		float edge = 1.0 - smoothstep(218.0, 288.0, abs(origin.x));
		VERTEX += swell * (edge / max(0.01, INSTANCE_CUSTOM.w));
	}
	VERTEX = arrival_detail(VERTEX, MODEL_MATRIX);
	leaf_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 n = normalize(leaf_normal);
	vec3 sun = normalize(sector_key);
	vec3 eye = normalize(mat3(INV_VIEW_MATRIX) * VIEW);
	float facing = abs(dot(n, eye));
	float key = dot(n, sun);
	bool bark = abs(UV.x - 0.18) < 0.003 || UV.x < 0.10;
	bool flower = abs(UV.x - 0.12) < 0.004 || UV.x > 0.8;
	float membrane = bark ? 0.0 : smoothstep(0.0, 0.78, UV.y);
	float base = smoothstep(0.0, bark ? 2.4 : 0.85, canopy_height);
	vec3 pigment = COLOR.rgb * mix(vec3(0.91, 0.92, 0.84), vec3(1.08, 1.06, 1.00), variation);
	// Bark has narrow vertical grooves. Cuticles carry mottled pigment that
	// fades before the projected detail becomes smaller than a pixel.
	float resolved = 1.0 - smoothstep(0.045, 0.25, length(fwidth(leaf_position)));
	if (graphics_tier > 0.5 && resolved > 0.0) {
		vec3 p = leaf_position * (bark ? vec3(9.2, 1.4, 9.2) : vec3(5.3));
		float n1 = dot(floor(p), vec3(1.0, 47.0, 113.0));
		vec4 h = n1 + vec4(0.0, 47.0, 113.0, 160.0);
		vec3 f = smoothstep(vec3(0.0), vec3(1.0), fract(p));
		vec4 r = mix(fract(sin(h) * 4375.54), fract(sin(h + 1.0) * 4375.54), f.x);
		float pattern = mix(mix(r.x, r.y, f.y), mix(r.z, r.w, f.y), f.z);
		float stripe = 1.0 - smoothstep(0.01, 0.13, abs(0.48 - pattern));
		float grain = bark ? 0.86 + 0.43 * pattern - 0.38 * stripe : 0.82 + 0.36 * pattern;
		pigment *= mix(1.0, grain, resolved);
	}
	vec3 leaf = pigment * (0.37 + 0.18 * n.y + 0.64 * max(key, 0.0));
	float transmit = max(-key, 0.0) * (0.12 + 0.69 * membrane);
	vec3 transmitted = flower ? vec3(1.0, 0.68, 0.44) : vec3(0.67, 0.90, 0.43);
	leaf += pigment * transmitted * transmit;
	float shine = pow(max(dot(reflect(-sun, n), eye), 0.0), 24.0);
	leaf += vec3(0.065, 0.077, 0.073) * membrane * (shine + 0.22 * pow(1.0 - facing, 3.0));
	leaf *= mix(0.58, 1.0, base) * sector_ambient;
	EMISSION = OUTPUT_IS_SRGB ? pow(max(leaf, vec3(0.0)), vec3(1.0 / 2.2)) : leaf;
	ALBEDO = pigment * 0.70;
	ROUGHNESS = bark ? 0.91 : mix(0.73, flower ? 0.64 : 0.49, membrane);
	SPECULAR = bark ? 0.08 : 0.21;
	detail_haze(length(VERTEX), ALBEDO, EMISSION, SPECULAR);
}
