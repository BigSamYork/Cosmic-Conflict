shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert;

global uniform vec3 sector_ambient;
instance uniform float contraction = 0.0;
varying vec3 tissue_position;
varying vec3 tissue_normal;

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

void vertex() {
	tissue_position = VERTEX;
	tissue_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 p = tissue_position;
	vec3 n = normalize(tissue_normal);
	vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0)).xyz);
	vec3 key = normalize(vec3(-0.45, 0.79, 0.64));
	float diffuse = max(dot(n, key), 0.0);
	float facing = max(dot(n, eye), 0.0);
	float broad = tissue_noise(4.0 * p);
	// Muscle bundles curve around the oblique ventricular axis under the epicardium.
	float fiber_axis = p.y + 0.44 * p.x + 0.6 * p.x * p.x + broad * 0.18;
	float grain = tissue_noise(vec3(fiber_axis * 45.0, p.x * 7.0, p.z * 11.0));
	float bundle = 1.0 - smoothstep(0.35, 0.55, grain);
	float resolved = 1.0 - smoothstep(0.006, 0.04, fwidth(fiber_axis));
	float muscle = 1.0 - smoothstep(0.1, 0.6, p.y);
	// A network of fine vessels lies under the moving outer membrane.
	// It blanches at systole, using the mesh's actual contraction and tempo.
	float perfusion = tissue_noise(vec3(13.0, 5.0, 11.0) * p + broad * 1.6);
	float wall = abs(perfusion - 0.51);
	float vessel = (1.0 - smoothstep(0.008, 0.048, wall)) * muscle * resolved;
	vec3 pigment = COLOR.rgb * (0.82 + 0.34 * broad);
	pigment *= 1.0 - 0.22 * resolved * muscle * bundle;
	pigment = mix(pigment, vec3(0.086, 0.0018, 0.009), vessel * (0.84 - 0.35 * contraction));
	pigment *= 1.0 + 0.14 * muscle * contraction;
	vec3 lit = pigment * (0.44 + 0.89 * diffuse) * sector_ambient;
	float glint = clamp(dot(n, normalize(eye + key)), 0.0, 1.0);
	float film = 0.045 * pow(glint, 7.0) + (0.22 + 0.29 * broad) * pow(glint, 88.0);
	vec3 reflected = reflect(-eye, n);
	float strip = 1.0 - smoothstep(0.018, 0.085, abs(reflected.y - 0.22 + (broad - 0.5) * 0.22));
	float rim = pow(1.0 - min(facing, 1.0), 3.0);
	lit += film * vec3(1.0, 0.83, 0.78) + rim * vec3(0.145, 0.015, 0.018);
	lit += vec3(0.51, 0.73, 0.84) * strip * (0.06 + 0.25 * rim) * (1.0 - 0.67 * vessel);
	EMISSION = OUTPUT_IS_SRGB ? pow(max(lit, vec3(0.0)), vec3(1.0 / 2.2)) : lit;
	ALBEDO = pigment;
	ROUGHNESS = 0.24 + 0.19 * broad - 0.05 * contraction;
	SPECULAR = 0.36;
}
