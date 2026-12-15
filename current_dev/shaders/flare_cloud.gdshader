shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled;
#include "radiance.gdshaderinc"
#include "plume.gdshaderinc"

instance uniform vec2 release;
instance uniform bool reduced = false;
varying flat vec4 ember;

void vertex() {
	vec4 data = INSTANCE_CUSTOM;
	float side = data.x;
	float seed = fract(data.y * 0.61803);
	float sample_id = data.z;
	float jitter = data.w;
	float delay = data.y * 0.017;
	float lag = sample_id < 1.0 ? 0.0 : 0.028 * sample_id + 0.021 * jitter;
	float t = max(0.0, release.x - delay - lag);
	float impulse = t / (1.0 + 0.24 * t);
	// Each decoy inherits the carrier transform. Fine sparks are sampled
	// at earlier points on its own trajectory and lag behind the hot head.
	vec3 drift = vec3(side * (5.4 + 5.3 * seed), 1.67 * sin(2.71 * data.y + seed * 1.2) - 0.82, -4.2 - 3.2 * seed);
	vec3 at = vec3(side * 1.16, -0.47, -8.2) + drift * impulse;
	at.y -= (1.24 + seed) * t * t;
	at.xy += lag * vec2(sin(31.0 * jitter), cos(19.0 * jitter)) * (0.8 + sample_id * 0.18);
	vec3 velocity = drift / pow(1.0 + 0.24 * t, 2.0);
	velocity.y -= (2.48 + seed * 2.0) * t;
	vec3 point = (MODELVIEW_MATRIX * vec4(at, 1.0)).xyz;
	vec2 direction = normalize((mat3(MODELVIEW_MATRIX) * velocity).xy + vec2(0.0001));
	vec2 normal = vec2(-direction.y, direction.x);
	vec2 p = UV * 2.0 - 1.0;
	float width = sample_id == 0.0 ? 0.91 : (sample_id < 4.0 ? 0.30 + lag * 1.9 : 0.057 + 0.067 * jitter);
	float stretch = sample_id == 0.0 ? 1.0 : sample_id < 4.0 ? 1.4 : 1.7 + 0.75 * jitter;
	point.xy += (direction * p.y * stretch + normal * p.x) * width;
	float power = smoothstep(0.0, 0.031, t) * (1.0 - smoothstep(0.26 + seed * 0.19, 1.0, release.y));
	power *= smoothstep(0.8, 3.5, -point.z);
	if (reduced && sample_id >= 4.0) {
		power = 0.0;
	}
	ember = vec4(sample_id, jitter, t, power);
	POSITION = power > 0.001 ? PROJECTION_MATRIX * vec4(point, 1.0) : vec4(0.0, 0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = dot(p, p);
	float age = ember.z;
	vec3 light;
	if (ember.x == 0.0) {
		float head = exp(-r * 112.0);
		float shell = exp(-r * 23.0) * 0.47 + exp(-r * 6.5) * 0.09;
		float flicker = 0.92 + 0.08 * sin(age * 29.0 + ember.y * 16.0);
		vec3 color = mix(vec3(1.28, 0.39, 0.07), vec3(2.55, 2.12, 1.43), exp(-age * 0.96));
		light = (color * head + vec3(1.0, 0.35, 0.068) * shell) * flicker;
	} else if (ember.x < 4.0) {
		vec2 cloud = plume(p, ember.y, age);
		light = mix(vec3(0.087, 0.028, 0.005), vec3(0.059, 0.058, 0.061), cloud.y) * cloud.x;
		light += vec3(0.62, 0.19, 0.022) * exp(-r * 12.0 - 0.63 * ember.x);
	} else {
		float heat = exp(-(ember.x - 4.0) * 0.49 - age * 0.36);
		light = vec3(1.0, 0.45, 0.07) * exp(-r * 4.7) * heat;
	}
	ALBEDO = radiance(light * ember.w);
	ALPHA = (1.0 - smoothstep(0.66, 1.0, r)) * (OUTPUT_IS_SRGB ? 0.76 : 1.0);
}
