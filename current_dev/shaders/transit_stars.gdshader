shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;

uniform float effect_opacity = 0.0;
uniform float travel = 0.0;
global uniform float graphics_tier;
varying vec3 starlight;
varying float energy;

void vertex() {
	// The pilot advances through a seeded cylinder. Both ends of a streak
	// follow the same star, so perspective alone sets its direction and speed.
	vec4 seed = INSTANCE_CUSTOM;
	float a = seed.x * TAU;
	float radius = mix(16.0, 112.0, seed.y);
	vec2 radial = vec2(cos(a), sin(a));
	float distance_to_eye = 4.0 + mod(seed.z * 370.0 - travel, 370.0);
	float exposure = mix(0.68, 1.0, seed.y) * (graphics_tier < 0.5 ? 0.48 : 1.0);
	float length_m = 1.9 + effect_opacity * exposure * (12.0 + 78.0 * seed.w * seed.w);
	float depth = distance_to_eye + UV.y * length_m;
	float metres_per_pixel = 2.0 * depth / (VIEWPORT_SIZE.y * PROJECTION_MATRIX[1][1]);
	float half_width = (1.95 + seed.w * 2.43) * metres_per_pixel;
	vec2 across = vec2(-radial.y, radial.x);
	VERTEX = vec3(radial * radius + across * (UV.x * 2.0 - 1.0) * half_width, -depth);
	float range = (1.0 - smoothstep(260.0, 374.0, distance_to_eye)) * smoothstep(4.0, 23.0, distance_to_eye);
	float center = smoothstep(0.075, 0.26, radius / depth);
	energy = range * center * effect_opacity * (0.28 + 0.68 * seed.w);
	starlight = mix(vec3(0.49, 0.737, 1.0), vec3(0.99, 0.84, 0.68), seed.z * seed.z * seed.z);
}

void fragment() {
	float x = abs(UV.x * 2.0 - 1.0);
	float t = UV.y;
	float head = smoothstep(0.0, 0.053, t);
	float trail = (1.0 - t) * (1.0 - 0.38 * t);
	float axis = x / (0.25 - t * 0.13);
	float stroke = exp(-axis * axis);
	float glint = exp(-x * x * 4.8);
	vec3 tint = mix(vec3(0.96, 0.98, 1.0), starlight, 0.4 + t * 0.6);
	ALBEDO = tint * (stroke * 1.72 + glint * 0.131);
	ALPHA = energy * head * trail;
}
