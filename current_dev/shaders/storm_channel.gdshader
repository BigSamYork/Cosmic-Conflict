shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled;

uniform float stroke_age = -0.26;
uniform bool quiet = false;
varying vec2 side_and_w;
varying float spread;
varying float view_depth;

void vertex() {
	vec4 view = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec4 next = PROJECTION_MATRIX * (view + MODELVIEW_MATRIX * vec4(NORMAL, 0.0));
	vec4 clip = PROJECTION_MATRIX * view;
	// Homogeneous tangent remains bounded as a strike crosses the camera.
	vec2 delta = (next.xy * clip.w - clip.xy * next.w) * VIEWPORT_SIZE;
	vec2 axis = dot(delta, delta) > 1e-10 ? normalize(delta) : vec2(1.0, 0.0);
	view_depth = -view.z;
	float scale = clamp(125.0 / max(1.0, view_depth), 0.47, 2.1);
	spread = mix(4.1, 16.0, UV2.y) * scale * clamp(VIEWPORT_SIZE.y / 970.0, 0.76, 1.86);
	clip.xy += vec2(-axis.y, axis.x) * UV.y * spread * 2.0 / VIEWPORT_SIZE * clip.w;
	side_and_w = vec2(UV.y, 1.0) * clip.w;
	POSITION = clip;
}

float discharge(float t, float progress, float decay) {
	float front = 1.0 - 79.0 * max(0.0, t);
	float lit = smoothstep(front - 0.064, front, progress);
	return step(0.0, t) * lit * exp(-decay * max(0.0, t));
}

void fragment() {
	float t = stroke_age;
	float descent = UV2.x;
	float branch = UV2.y;
	// The narrow streamer's ragged edge is subpixel at long range.
	// The collision path and both ends stay exactly where they were.
	float path = UV.x * (0.23 + 0.77 * branch);
	float jitter = 0.53 * sin(path * 529.0) + 0.32 * sin(path * 1103.0) + 0.15 * cos(path * 1871.0);
	jitter *= smoothstep(0.0, 0.05, UV.x) * (1.0 - smoothstep(0.95, 1.0, UV.x));
	float side = abs(side_and_w.x / max(0.00001, side_and_w.y) + jitter * 0.041);
	float trunk = step(0.9, branch);
	float taper = mix(1.0 - 0.96 * pow(UV.x, 1.21), 0.94 + 0.06 * descent, trunk);
	float radius = max(0.24, spread * (0.056 + 0.027 * trunk) * taper);
	float pixels = side * spread;
	float leader = smoothstep(-0.26, -0.005, t);
	float stepped = (floor(leader * 18.0) + smoothstep(0.0, 0.45, fract(leader * 18.0))) / 18.0;
	float power = (0.24 + 0.08 * leader) * (1.0 - smoothstep(stepped - 0.052, stepped + 0.007, descent));
	if (t >= 0.0) {
		power = 0.18 * exp(-2.8 * t) + 2.14 * discharge(t, descent, 13.0);
		power += 1.58 * discharge(t - 0.22, descent, 16.0);
		power += 1.09 * discharge(t - 0.53, descent, 15.0);
		if (quiet) { power = 0.77 * exp(-3.0 * t); }
	}
	float falloff = 1.0 - smoothstep(0.68, 0.85, t);
	float current = power * branch * taper * falloff;
	float arc = 1.0 - smoothstep(max(0.0, radius * 0.48 - 0.32), radius + 0.58, pixels);
	float haze = exp(-4.82 * side) * (1.0 - smoothstep(0.63, 1.0, side));
	vec3 filament = mix(vec3(0.38, 0.58, 1.0), vec3(0.97, 0.99, 1.0), smoothstep(0.18, 0.84, current));
	vec3 corona = vec3(0.15, 0.31, 0.75) * haze * (0.34 + 0.66 * trunk);
	float visibility = smoothstep(0.32, 1.4, view_depth) * (1.0 - smoothstep(460.0, 720.0, view_depth));
	ALBEDO = (filament * arc + corona) * max(1.0, current);
	ALPHA = min(1.0, current) * visibility;
}
