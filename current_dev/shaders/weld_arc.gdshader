shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled;

uniform float cycle;
uniform float side = 1.0;
varying vec3 heat;
varying float intensity;
varying float streak;

float seeded(float id) {
	return fract(sin(id * 16.341 + 0.071) * 4538.14);
}

void vertex() {
	vec2 offset = VERTEX.xy;
	if (INSTANCE_ID == 0) {
		// The arc pulses while the torch is live. Particles below continue to
		// cool after the arc goes out.
		intensity = (1.0 - smoothstep(0.44, 0.53, cycle)) * (0.83 + 0.16 * sin(cycle * 97.0));
		heat = vec3(0.74, 0.90, 1.0);
		streak = 0.0;
		VERTEX = transpose(mat3(MODELVIEW_MATRIX)) * vec3(offset * (0.25 + 0.34 * intensity), 0.0);
	} else {
		float id = float(INSTANCE_ID);
		float birth = seeded(id + 6.1) * 0.49;
		float duration = 0.32 + 0.31 * seeded(id);
		float t = clamp(cycle - birth, 0.0, duration);
		float u = t / duration;
		intensity = smoothstep(0.0, 0.015, t) * (1.0 - smoothstep(0.32, 1.0, u));
		vec3 velocity = vec3(side * (0.25 + 3.55 * seeded(id * 2.4)), seeded(id + 0.5) * 3.35 - 1.65,
			(seeded(id * 1.1) - 0.5) * 4.25);
		vec3 gravity = vec3(0.0, -9.81, 0.0);
		vec3 center = (velocity + 0.5 * gravity * t) * t;
		vec2 motion = (mat3(MODELVIEW_MATRIX) * (velocity + gravity * t)).xy;
		vec2 direction = normalize(motion + vec2(0.0, 0.0001));
		vec2 blur = motion * 0.022 * offset.y + vec2(-direction.y, direction.x) * offset.x * 0.023;
		VERTEX = center + transpose(mat3(MODELVIEW_MATRIX)) * vec3(blur, 0.0);
		heat = mix(vec3(1.2, 0.86, 0.41), vec3(0.94, 0.093, 0.012), sqrt(u));
		streak = 1.0;
	}
}

void fragment() {
	vec2 pixel = UV * 2.0 - 1.0;
	float r = dot(pixel, pixel);
	float halo = exp(-r * 5.8) * 0.37 + 1.85 * exp(-r * 47.0);
	float spark = 1.0 - smoothstep(0.04, 0.95, r);
	ALBEDO = OUTPUT_IS_SRGB ? pow(heat, vec3(1.0 / 2.2)) : heat;
	ALPHA = clamp(mix(halo, spark, streak) * intensity, 0.0, 1.0);
}
