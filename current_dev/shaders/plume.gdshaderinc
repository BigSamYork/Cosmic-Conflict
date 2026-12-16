// A smoothly advected density field for small translucent clouds.
// Return density and local illumination separately so gas can occlude
// the cool side without losing the rim lit by a nearby flash.
float plume_hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float plume_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 w = fract(p);
	w = w * w * (3.0 - 2.0 * w);
	float a = mix(plume_hash(i), plume_hash(i + vec2(1.0, 0.0)), w.x);
	float b = mix(plume_hash(i + vec2(0.0, 1.0)), plume_hash(i + 1.0), w.x);
	return mix(a, b, w.y);
}

vec2 plume(vec2 p, float seed, float life) {
	vec2 drift = vec2(0.74, -1.1) * life;
	vec2 cell = p * 3.4 + vec2(seed, -seed) * 26.3;
	float curl = plume_noise(cell + drift);
	float middle = plume_noise(cell.yx * 2.45 + 1.14 * curl - drift);
	float dust = plume_noise(cell * 6.55 - 1.7 * middle + drift);
	float n = 0.56 * curl + 0.29 * middle + 0.15 * dust;
	float r = dot(p, p);
	float density = (1.0 - smoothstep(0.02, 0.90, r + 0.81 * (0.52 - n)))
		* (1.0 - smoothstep(0.65, 0.99, r)) * (0.18 + 0.82 * n);
	return vec2(density, clamp(0.29 + 0.83 * n - 0.27 * p.y - 0.19 * density, 0.0, 1.0));
}
