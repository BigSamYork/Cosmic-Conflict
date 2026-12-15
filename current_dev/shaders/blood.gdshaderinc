#include "plume.gdshaderinc"

// The wet cap is thicker and more absorptive than the narrowing tail.
// As the bead rounds off, its reflected highlight follows the surface.
vec4 blood_bead(vec2 uv, float variation, float life) {
	float phase = variation * 11.5 + life * 4.6;
	float taper = (0.17 + 0.21 * variation) * (1.0 - smoothstep(0.15, 0.77, life));
	vec2 p = vec2(uv.x + sin(phase) * 0.13 * uv.y * uv.y, uv.y * 1.04);
	p.x *= 1.13 + 0.22 * variation - taper * uv.y;
	p.x += 0.053 * sin(uv.y * 5.0 + phase);
	float rr = dot(p, p);
	float depth = sqrt(max(0.0, 1.0 - rr));
	vec3 normal = normalize(vec3(p.x, -p.y, depth) + vec3(0.0001));
	vec3 key = normalize(vec3(-0.43 + 0.24 * cos(phase), 0.53, 0.76));
	float shine = pow(max(dot(normal, key), 0.0), mix(28.0, 65.0, variation));
	vec3 thin = mix(vec3(0.23, 0.005, 0.004), vec3(0.49, 0.012, 0.008), variation);
	vec3 thick = mix(vec3(0.032, 0.0009, 0.0012), vec3(0.14, 0.002, 0.003), variation);
	vec3 light = mix(thin, thick, depth) + vec3(0.48, 0.32, 0.25) * shine;
	float aa = min(fwidth(rr), 0.35);
	return vec4(light, 1.0 - smoothstep(0.82 - aa, 1.0, rr));
}

vec4 blood_mist(vec2 p, float seed, float life) {
	vec2 fog = plume(p * vec2(1.04, 1.0), seed, life);
	float veil = plume_noise(vec2(11.0 * p.x, 3.5 * p.y + 2.8 * life) + 7.6 * seed);
	float density = fog.x * (0.34 + 0.40 * veil);
	return vec4(mix(vec3(0.076, 0.001, 0.002), vec3(0.33, 0.017, 0.009), fog.y), density);
}
