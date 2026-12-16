shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert;

global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
global uniform float graphics_tier;
instance uniform float contraction = 0.0;
varying vec3 tissue_position;

float hash_cell(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float tissue_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec2 z = vec2(0, 1);
	return mix(mix(mix(hash_cell(i), hash_cell(i + z.yxx), f.x),
				   mix(hash_cell(i + z.xyx), hash_cell(i + z.yyx), f.x), f.y),
			   mix(mix(hash_cell(i + z.xxy), hash_cell(i + z.yxy), f.x),
				   mix(hash_cell(i + z.xyy), hash_cell(i + z.yyy), f.x), f.y), f.z);
}

// Inverse of the Systole shape key in living_modules.py. Use the deformed
// normal for light, but sample muscle fibres on the relaxed ventricle.
vec3 resting_point(vec3 p) {
	float height = p.y;
	float w = 0.0;
	for (int i = 0; i < 3; i++) {
		w = 1.0 - smoothstep(-0.89, 0.53, height);
		height = p.y - 0.22 * w * contraction;
	}
	float angle = 0.18 * w;
	float x_size = 1.0 - 0.15 * w;
	float z_size = 1.0 + 0.15 * w;
	vec4 m = mix(vec4(1.0, 0.0, 0.0, 1.0),
		vec4(x_size * cos(angle), x_size * sin(angle), -z_size * sin(angle),
		     z_size * cos(angle)), contraction);
	vec2 pt = p.xz + vec2(0.06 * w * contraction, 0.0);
	p.xz = vec2(m.w * pt.x - m.y * pt.y, m.x * pt.y - m.z * pt.x) /
		max(m.x * m.w - m.y * m.z, 0.001);
	p.y = height;
	return p;
}

void vertex() {
	tissue_position = resting_point(VERTEX);
}

void fragment() {
	vec3 p = tissue_position;
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	vec3 key = normalize(sector_key);
	float muscle = 1.0 - smoothstep(0.1, 0.61, p.y);
	float broad = tissue_noise(4.8 * p);
	float width = length(fwidth(p));
	float close = 1.0 - smoothstep(0.005, 0.042, width);
	float bundles = 1.0 - smoothstep(0.023, 0.088, width);

	// Follow the long ventricular axis as it curls under the apex. Cross
	// fibres are fainter and disappear first in the approach view.
	float axis = p.x + 0.24 * p.y - 0.036;
	float helix = p.y + 0.39 * axis + 0.68 * axis * axis + 0.12 * broad;
	float ridge = tissue_noise(vec3(helix * 20.0, axis * 5.7, p.z * 7.0));
	float fine = tissue_noise(vec3(helix * 63.0, axis * 13.0, p.z * 15.0));
	float grain = close * (fine - 0.5);
	float relief = bundles * (ridge - 0.5) + 0.24 * grain;

	// Filter the capillaries at their projected size. The broad blush
	// changes colour at systole without moving the branching pattern.
	float perfusion = tissue_noise(vec3(16.0, 5.0, 13.0) * p + broad * 1.38 + 0.32 * ridge);
	float wall = abs(perfusion - 0.51);
	float limit = 0.051 + 0.45 * fwidth(wall);
	float branch = smoothstep(0.27, 0.66, ridge + 0.17 * grain);
	float vessel = (1.0 - smoothstep(0.003, limit, wall)) * close * branch;
	float film = clamp(0.38 + 0.47 * broad + 0.27 * grain - 0.35 * vessel, 0.0, 1.0);
	vec3 pigment = COLOR.rgb * (0.71 + 0.5 * broad);
	pigment *= 1.0 + muscle * (0.41 * relief + 0.16 * grain);
	pigment = mix(pigment, vec3(0.067, 0.0017, 0.008), vessel * (0.48 - 0.19 * contraction));
	pigment += vec3(0.028, 0.0044, 0.0019) * muscle * contraction;

	vec3 normal = normalize(NORMAL);
	if (graphics_tier > 0.5) {
		vec3 dx = dFdx(VERTEX);
		vec3 dy = dFdy(VERTEX);
		float height = 0.036 * relief * muscle + 0.0035 * vessel + 0.004 * grain;
		vec3 slope = (dx * dFdx(height) + dy * dFdy(height)) /
			max(0.000003, dot(dx, dx) + dot(dy, dy));
		slope -= normal * dot(slope, normal);
		normal = normalize(normal - slope * min(1.0, 0.17 / max(0.001, length(slope))));
		NORMAL = normal;
	}
	vec3 n = normalize(mat3(INV_VIEW_MATRIX) * normal);
	float diffuse = max(dot(n, key), 0.0);
	float facing = clamp(dot(n, eye), 0.0, 1.0);
	float rim = pow(1.0 - facing, 3.0);
	float back = max(0.0, -dot(n, key));
	vec3 lit = pigment * (vec3(0.29, 0.25, 0.295) + vec3(0.91, 0.78, 0.73) * diffuse);
	lit += vec3(0.109, 0.013, 0.011) * (0.44 + back) * rim;
	vec3 half_vector = normalize(eye + key + vec3(0.00001));
	float glint = clamp(dot(n, half_vector), 0.0, 1.0);
	float sheen = (0.033 + 0.012 * film) * pow(glint, 10.0);
	float wet = (0.063 + 0.36 * close) * film * pow(glint, 45.0 + 48.0 * film);
	lit += vec3(1.0, 0.78, 0.67) * (sheen + wet);
	lit *= sector_ambient;
	EMISSION = OUTPUT_IS_SRGB ? pow(max(lit, vec3(0.0)), vec3(1.0 / 2.2)) : lit;
	ALBEDO = pigment;
	ROUGHNESS = 0.52 - 0.18 * film - 0.032 * contraction;
	SPECULAR = 0.31;
}
