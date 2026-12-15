shader_type canvas_item;
render_mode unshaded;

uniform float age = 0.0;
uniform float approach = 0.0;

// All distances below are fractions of the outer barrel radius. Keep
// the iris and sensor on a deeper optical plane than the fixed cover.
float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float band(float r, float center, float width, float aa) {
	return 1.0 - smoothstep(width, width + aa, abs(r - center));
}

float window(vec2 p, vec2 size, float edge) {
	vec2 dist = abs(p) - size;
	return 1.0 - smoothstep(0.0, edge, max(dist.x, dist.y));
}

vec3 barrel(vec2 p, float r, float aa, float grain) {
	vec2 direction = p / max(r, 0.001);
	float angle = atan(p.y, p.x + 0.00001);
	float key = dot(direction, vec2(-0.51, -0.86));
	float grazing = pow(abs(key), 8.0);
	float shoulder = band(r, 0.895, 0.072, aa);
	float retaining = band(r, 0.775, 0.041, aa);
	float bevel = band(r, 0.953, 0.014, aa) + band(r, 0.742, 0.009, aa);
	float grind = sin(492.0 * r + 5.2 * grain) * (1.0 - smoothstep(0.004, 0.014, aa));
	float finish = (0.67 + 0.34 * key + 0.21 * grazing + 0.11 * grain + 0.032 * grind);
	vec3 metal = vec3(0.042, 0.049, 0.059);
	metal += vec3(0.157, 0.168, 0.171) * shoulder + vec3(0.076, 0.087, 0.097) * retaining;
	metal *= finish;
	metal += vec3(0.36, 0.405, 0.43) * bevel * (0.14 + grazing * 0.83);
	float seal = band(r, 0.817, 0.013, aa) + band(r, 0.968, 0.008, aa);
	metal *= 1.0 - 0.77 * seal;
	metal += vec3(0.20, 0.108, 0.049) * band(r, 0.792, 0.004, aa) * (0.4 + key * 0.34);
	// Counterbored fasteners with a dark slot and a lit far wall.
	float pitch = TAU / 6.0;
	float seat = floor(angle / pitch + 0.38) * pitch + 0.12 * pitch;
	vec2 local = p - vec2(cos(seat), sin(seat)) * 0.89;
	float screw = length(local);
	float fastener = 1.0 - smoothstep(0.035, 0.036 + aa, screw);
	float slot = dot(local, vec2(cos(2.0 * seat), sin(2.0 * seat)));
	float steel = 0.208 + dot(local, vec2(1.5, 2.5)) + 0.081 * grain;
	steel *= 1.0 - 0.78 * band(slot, 0.0, 0.003, aa);
	metal *= 1.0 - 0.79 * band(screw, 0.036, 0.008, aa);
	return mix(metal, vec3(steel * finish), fastener);
}

vec3 aperture(vec2 q, float closing, float settle, float aa, float grain) {
	float r = length(q);
	float pitch = TAU / 9.0;
	float angle = atan(q.y, q.x + 0.00001);
	float rotation = closing * 0.61 - settle * 0.088;
	// Each leaf curves away from the opening. Its inner edge is straight,
	// so the variable opening resolves as a small nine-sided diaphragm.
	float sweep = angle + rotation - r * (0.69 + 0.33 * closing);
	float leaf = floor(sweep / pitch + 0.5);
	float phi = sweep - leaf * pitch;
	float width = 0.366 - closing * 0.226 + settle * 0.055;
	float stop = r * cos(phi) - width;
	float seam = (0.5 * pitch - abs(phi)) * r;
	float overlap = smoothstep(0.0, 0.038, seam);
	float brush = 0.8 + 0.15 * sin(leaf * pitch * 3.0) + 0.09 * grain;
	float shade = 0.71 + 0.43 * cos(leaf * pitch - rotation + 1.97) + 0.21 * phi;
	float reflection = pow(max(0.0, cos(sweep + 2.05 - 0.17 * phi)), 7.0);
	vec3 blades = vec3(0.178, 0.204, 0.229) * brush * shade;
	blades += vec3(0.131, 0.163, 0.182) * reflection;
	blades *= (0.25 + 0.75 * overlap) * (0.88 - 0.51 * smoothstep(0.48, 0.73, r));
	blades += vec3(0.15, 0.16, 0.17) * band(seam, 0.011, 0.001, aa) * step(0.0, phi);
	// An amber sensor illuminates the underside of the inner knife edges.
	vec3 ember = vec3(0.89, 0.285, 0.075);
	blades += ember * exp(-max(0.0, stop) * 14.0) * (0.16 + 0.30 * shade);
	float well = smoothstep(-0.16, -0.008, stop);
	vec3 cavity = vec3(0.012, 0.007, 0.010) + ember * well * well * (0.19 + 0.072 * grain);
	vec2 glint = q - vec2(0.031, 0.027);
	cavity += ember * 0.26 * exp(-dot(glint, glint) * 622.0);
	return mix(cavity, blades, smoothstep(-aa, aa, stop));
}

vec3 dome(vec2 p, vec3 inner, float r, float settle) {
	// Reflect straight bars in a curved cover. The far side is blackened
	// inside the retaining ring and catches a glancing blue reflection.
	vec2 xy = p * 1.21;
	vec3 normal = normalize(vec3(xy, sqrt(max(0.012, 1.0 - dot(xy, xy)))));
	vec3 ray = reflect(normalize(vec3(0.05 * settle, 0.02, -1.0)), normal);
	vec2 lamps = mat2(vec2(0.929, 0.37), vec2(-0.37, 0.929)) * ray.xy;
	vec2 long_bar = lamps + vec2(0.438, 0.561);
	long_bar.y -= 0.118 * long_bar.x * long_bar.x;
	float key = window(long_bar, vec2(0.325, 0.017), 0.027) * smoothstep(0.12, 0.40, ray.z);
	key += 0.29 * window(long_bar + vec2(0.0, -0.092), vec2(0.294, 0.012), 0.029)
		* smoothstep(0.12, 0.40, ray.z);
	float glint = dot(lamps + vec2(0.089, 0.581), lamps + vec2(0.089, 0.581));
	key *= 0.81 + 0.31 * abs(long_bar.x);
	key += 0.46 * exp(-239.0 * glint) + 0.13 * exp(-31.0 * glint);
	float reflected_sky = smoothstep(0.43, 0.92, -ray.y);
	float glancing = pow(1.0 - normal.z, 2.0);
	float roll = exp(-36.0 * abs(ray.x - 0.88)) * smoothstep(0.34, 0.78, normal.z);
	vec3 reflection = vec3(0.59, 0.68, 0.73) * key;
	reflection += vec3(0.094, 0.155, 0.212) * reflected_sky * (0.22 + glancing * 4.1);
	reflection += vec3(0.205, 0.14, 0.075) * roll * (0.38 + ray.y * 0.28);
	return inner * (1.0 - 0.86 * smoothstep(0.58, 0.722, r)) + reflection;
}

void fragment() {
	float lock = smoothstep(0.50, 0.616, age);
	float settle = smoothstep(0.641, 0.972, age);
	float reveal = smoothstep(0.012, 0.38, age) * (1.0 - smoothstep(0.90, 1.51, age));
	vec2 p = (UV - 0.5) * 2.0;
	float band_t = floor(UV.y * 107.0) + floor(age * 31.0);
	float disruption = 1.0 - smoothstep(0.0, 0.054, abs(age - 0.61));
	p.x += (hash(vec2(band_t, 9.0)) - 0.5) * 0.027 * disruption;
	p /= max(approach, 0.10);
	float r = length(p);
	float aa = clamp(fwidth(r), 0.002, 0.046);
	float grain = hash(floor(p * 341.0)) - 0.5;
	vec2 offset = vec2(0.069, -0.032) * (lock - 0.38 * settle);
	vec2 q = (p - offset) * (1.0 + 0.217 * r * r);
	vec3 leaves = aperture(q, lock, settle, aa, grain);
	vec3 glass = dome(p, leaves, r, settle);
	vec3 color = mix(glass, barrel(p, r, aa, grain), smoothstep(0.709, 0.715 + aa, r));
	float opacity = reveal * (1.0 - smoothstep(0.958, 0.989, r));
	COLOR = vec4(color, opacity * (0.76 + 0.21 * lock));
}
