shader_type spatial;
render_mode unshaded, cull_disabled;
#include "palette.gdshaderinc"
#include "canopy_tissue.gdshaderinc"

global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
global uniform float graphics_tier;
uniform float charge : hint_range(0.0, 1.0) = 0.0;
uniform float gape : hint_range(0.0, 1.0) = 0.0;
uniform sampler2D scales : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 spine[15];
uniform vec3 across[15];
uniform vec3 upward[15];
varying vec3 rest;
varying vec3 local_normal;
varying vec3 creature_normal;
varying float soil_height;

void vertex() {
	rest = VERTEX;
	local_normal = NORMAL;
	if (UV2.y > 1.5) {
		// Both endpoints of the cheek follow their respective jaw bones.
		float upper = UV2.y > 2.5 ? 0.0 : -0.084 * gape;
		float a = mix(upper, 0.028 + 0.535 * gape, UV2.x);
		mat2 hinge = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
		VERTEX.yz = hinge * VERTEX.yz;
		NORMAL.yz = hinge * NORMAL.yz;
	} else if (UV2.y > 0.5) {
		// One sweep, hinged to the same centreline as the collision capsules.
		float s = clamp(VERTEX.z / 2.5, 0.0, 14.0);
		int i = min(int(s), 13);
		float f = s - float(i);
		vec3 u = normalize(mix(across[i], across[i + 1], f));
		vec3 v = mix(upward[i], upward[i + 1], f);
		vec3 w = normalize(cross(u, v));
		v = cross(w, u);
		vec3 centre = mix(spine[i], spine[i + 1], f);
		VERTEX = centre + u * VERTEX.x + v * VERTEX.y;
		NORMAL = mat3(u, v, w) * NORMAL;
	}
	soil_height = VERTEX.y;
	creature_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

vec3 cornea(vec3 p, vec3 n, vec3 view, vec3 light, bool intact) {
	vec3 half_ray = normalize(view + light);
	float projection = max(0.0, dot(n, half_ray));
	vec3 glint = vec3(0.93, 1.0, 0.97) * (1.8 * pow(projection, 208.0) + 0.081 * pow(projection, 43.0));
	vec3 sky = reflect(-view, n);
	glint += vec3(0.105, 0.136, 0.114) * smoothstep(0.27, 0.86, sky.y) * (0.33 + 0.67 * smoothstep(-0.5, 0.2, sky.x));
	vec2 q = (p.xy + vec2(0.0, 0.025)) * vec2(2.11, 2.36);
	float r = length(q);
	float edge = max(0.018, length(fwidth(q)) * 0.43);
	float grit = tissue(vec3(q * 8.0, 1.7));
	if (!intact) {
		float closure = smoothstep(0.01, 0.08 + edge, abs(q.y + 0.14 * q.x - 0.18 * grit));
		return vec3(0.103, 0.067, 0.042) * (0.32 + 0.65 * grit) * closure + 0.25 * glint;
	}
	// Dark radial fibres meet a slightly irregular limbal ring. The pupil
	// contracts inside the globe, preserving the wet reflection above it.
	float theta = atan(q.y, q.x + 0.00001);
	float fibre = sin(49.0 * theta + 0.8 * r + 5.3 * grit);
	float fine = 1.0 - smoothstep(0.036, 0.18, edge);
	float iris = 1.0 - smoothstep(0.91 - edge, 1.0 + edge, r + 0.04 * grit);
	vec2 slit = q * vec2(mix(2.35, 6.8, smoothstep(0.06, 0.94, charge)), 1.29);
	float pupil = smoothstep(0.86 - edge, 0.95 + edge, length(slit));
	float veins = 0.60 + fine * (0.12 * fibre + 0.57 * (grit - 0.5));
	float ring = exp(-24.0 * (r - 0.64) * (r - 0.64));
	vec3 pigment = mix(vec3(0.43, 0.181, 0.033), vec3(0.82, 0.043, 0.008), charge);
	vec3 radiance = pigment * veins * (0.53 + 0.64 * ring + charge * (0.08 + 0.63 * ring));
	vec3 bed = vec3(0.016, 0.011, 0.005) * (1.0 + grit);
	float lid = 0.39 + 0.61 * (1.0 - smoothstep(0.08, 0.94, q.y));
	vec3 color = mix(bed, radiance * pupil, iris) * lid;
	float annulus = exp(-88.0 * (r - 0.51) * (r - 0.51));
	float bite = pow(max(0.0, 1.0 - length((q + vec2(0.27, -0.24)) * vec2(3.8, 5.9))), 2.0);
	return color + glint + vec3(1.44, 1.56, 1.46) * bite
		+ charge * pupil * annulus * vec3(0.69, 0.102, 0.016);
}

void fragment() {
	vec3 n = normalize(creature_normal);
	vec3 view = normalize(mat3(INV_VIEW_MATRIX) * VIEW);
	n = faceforward(n, -view, n);
	vec3 sun = normalize(sector_key);
	vec3 p = rest;
	vec3 lit;
	if (abs(UV.y) > 0.5) {
		lit = cornea(p, n, view, sun, UV.y > 0.0);
	} else {
		bool earth = UV2.y < -0.5;
		bool trunk = UV2.y > 0.5 && UV2.y < 1.5;
		float scale_mask = UV2.y > 1.5 ? 0.0 : UV2.x;
		float pitch = length(fwidth(p));
		float detail = 1.0 - smoothstep(0.04, 0.27, pitch);
		float wet = UV.x;
		float patch = tissue(p * vec3(1.0, 0.94, 0.77));
		float grain = tissue(6.7 * p + 0.83 * patch);
		float micro = graphics_tier > 0.5 ? tissue(22.8 * p + 2.7 * grain) : grain;
		float relief = (grain - 0.5) * 0.014 + (micro - 0.5) * 0.004;
		float staining = 0.73 + 0.46 * patch + 0.24 * (grain - 0.5) * detail;
		vec3 pigment = pow(max(COLOR.rgb, vec3(0.001)), vec3(2.2)) * staining;
		float shade = 1.0;
		if (earth) {
			relief *= 2.75;
			shade = 0.24 + 0.76 * smoothstep(-1.04, 0.65, p.y);
			pigment *= 0.72 + 0.74 * mix(grain, micro, detail);
			wet = 0.51 - 0.19 * patch;
		} else if (scale_mask > 0.001) {
			// Pigment, crest and scale pocket use a stable rest-space
			// projection at smaller spacing over the cheeks and muzzle.
			float fine = 1.0 - smoothstep(0.048, 0.23, pitch);
			vec3 weights = pow(abs(normalize(local_normal)), vec3(5.0));
			weights /= max(dot(weights, vec3(1.0)), 0.001);
			vec3 coord = p * (trunk ? 0.194 : 0.44);
			vec3 cells = texture(scales, coord.zy).rgb * weights.x
				+ texture(scales, coord.xz).rgb * weights.y
				+ texture(scales, coord.xy).rgb * weights.z;
			float amount = scale_mask * (trunk ? mix(0.24, 1.0, detail) : fine);
			relief += cells.r * (trunk ? 0.065 : 0.023) * amount;
			pigment *= 1.0 + 0.65 * (cells.g - 0.49) * amount;
			shade *= 1.0 - cells.b * amount * 0.65;
			float mottle = smoothstep(0.38, 0.69, patch * 0.74 + grain * 0.26);
			pigment = mix(pigment, pigment * vec3(0.61, 0.66, 0.61), mottle * scale_mask);
			wet *= 0.72 + cells.r * 0.46;
			if (trunk) {
				// Broken olive saddles fade out across the softer underside.
				vec2 radial = normalize(p.xy);
				float angle = acos(clamp(radial.y, -1.0, 1.0));
				float wave = cos(p.z * 1.19 + 0.82 * patch + 0.14 * p.x);
				float patch_edge = wave + cos(3.45 * angle + 0.35 * sin(p.z * 2.44)) + 0.53 * grain;
				float edge = smoothstep(-0.14, 0.31, patch_edge);
				float cover = 1.0 - smoothstep(1.51, 2.47, angle);
				pigment *= mix(vec3(1.0), vec3(0.26, 0.29, 0.34), edge * cover);
				pigment *= mix(vec3(1.0), vec3(1.41, 1.15, 0.81), cover * exp(-32.0 * patch_edge * patch_edge));
				shade *= 0.42 + 0.58 * smoothstep(0.1, 3.6, soil_height);
			} else {
				float stripe = smoothstep(0.07, 0.31, p.y - p.z * 0.134 + 0.21 * patch);
				stripe *= 1.0 - smoothstep(0.27, 1.06, p.y - p.z * 0.154 + 0.17 * patch);
				pigment *= mix(vec3(1.0), vec3(0.36, 0.31, 0.33), stripe * smoothstep(2.44, 3.78, abs(p.x)));
			}
		}
		if (wet >= 0.68) {
			shade *= 0.45 + 0.55 * smoothstep(1.2, 4.6, p.z);
			relief *= 0.39;
		}
		vec3 nv = skin_normal(VERTEX, mat3(VIEW_MATRIX) * n, relief * detail);
		n = normalize(mat3(INV_VIEW_MATRIX) * nv);
		float key = max(0.0, dot(n, sun));
		float rim = pow(1.0 - max(0.0, dot(n, view)), 3.5);
		float spec = pow(max(dot(n, normalize(view + sun)), 0.0), mix(31.0, 117.0, wet));
		vec3 bounce = vec3(0.31, 0.38, 0.34) + 0.18 * n.y;
		lit = pigment * (bounce + vec3(0.88, 0.81, 0.68) * key);
		lit += vec3(0.91, 0.94, 0.89) * (spec * (0.011 + 0.37 * wet * wet) + rim * 0.051 * wet);
		vec3 reflection = reflect(-view, n);
		float film = smoothstep(0.58, 0.88, wet) * smoothstep(0.12, 0.75, reflection.y);
		lit += vec3(0.074, 0.091, 0.082) * film * (0.32 + 0.49 * grain + rim);
		lit *= shade * (vec3(0.16) + 0.84 * sector_ambient);
	}
	lit = highlight_rolloff(lit);
	ALBEDO = OUTPUT_IS_SRGB ? pow(lit, vec3(1.0 / 2.2)) : lit;
}
