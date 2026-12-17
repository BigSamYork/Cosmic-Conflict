shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never;

uniform float effect_opacity = 0.0;
uniform float travel = 0.0;
global uniform float graphics_tier;
varying vec3 starlight;
varying float energy;
varying vec2 meteor_uv;
varying flat float seed_phase;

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
	// Vulkan inverts clip Y; the pixel footprint must be positive on both renderers.
	float focal_px = 0.5 * VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1]);
	float metres_per_pixel = depth / focal_px;
	float half_width = (1.95 + seed.w * 2.43) * metres_per_pixel;
	vec2 across = vec2(-radial.y, radial.x);
	meteor_uv = UV;
	seed_phase = seed.x * 31.0 + seed.z * 17.0;
	if (graphics_tier > 1.5) {
		// Reserve space ahead of the leading edge for the round hot core.
		// Measure the projected trail in pixels so distant heads don't stretch.
		float head_px = (4.0 + 10.0 * seed.w * seed.w) * (1.26 - 0.62 * smoothstep(42.0, 320.0, distance_to_eye));
		float trail_px = radius * length_m * focal_px / (distance_to_eye * (distance_to_eye + length_m));
		half_width = head_px * metres_per_pixel;
		radius += (1.0 - UV.y) * half_width;
		meteor_uv = vec2(UV.x * 2.0 - 1.0, mix(-1.0, trail_px / head_px, UV.y));
	}
	VERTEX = vec3(radial * radius + across * (UV.x * 2.0 - 1.0) * half_width, -depth);
	float range = (1.0 - smoothstep(260.0, 374.0, distance_to_eye)) * smoothstep(4.0, 23.0, distance_to_eye);
	float center = smoothstep(0.075, 0.26, radius / depth);
	energy = range * center * effect_opacity * (0.28 + 0.68 * seed.w);
	starlight = mix(vec3(0.49, 0.737, 1.0), vec3(0.99, 0.84, 0.68), seed.z * seed.z * seed.z);
}

void fragment() {
	if (graphics_tier > 1.5) {
		float d = max(0.0, meteor_uv.y);
		float fade = 1.0 - smoothstep(0.23, 1.0, UV.y);
		float wave = sin(d * 3.1 + seed_phase - travel * 0.024);
		float swirl = sin(d * 6.7 - seed_phase + wave);
		float x = meteor_uv.x + (wave + swirl * 0.32) * smoothstep(0.0, 4.0, d) * 0.067;
		float radius2 = dot(meteor_uv, meteor_uv);
		float core = exp(-radius2 * 25.0);
		float corona = exp(-radius2 * 4.7);
		float shape = x / (0.155 + 0.11 * exp(-d) + 0.028 * swirl);
		float wake = smoothstep(-0.2, 0.15, meteor_uv.y) * fade;
		float stream = exp(-shape * shape) * (0.71 + 0.23 * wave) * exp(-d * 0.13);
		float veil = exp(-x * x * 6.0) * (0.20 + 0.05 * swirl);
		float ember = exp(-pow(abs(x - 0.23 * sin(seed_phase + d)), 2.0) * 180.0)
			* pow(max(0.0, swirl), 8.0) * smoothstep(0.5, 1.8, d);
		vec3 plasma = mix(vec3(0.17, 0.54, 1.0), vec3(1.0, 0.43, 0.12), smoothstep(0.77, 0.93, starlight.r));
		vec3 tint = mix(plasma, starlight, exp(-d * 0.47));
		ALBEDO = vec3(1.0, 0.98, 0.92) * core * 3.4 + tint * corona * 1.6
			+ wake * (tint * stream * 1.95 + plasma * veil + starlight * ember * 0.7);
		ALPHA = energy * (1.0 - smoothstep(0.77, 1.0, abs(x))) * (1.0 - smoothstep(0.88, 1.0, UV.y));
	} else {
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
}
