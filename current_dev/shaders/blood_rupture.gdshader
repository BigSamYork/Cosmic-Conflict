shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

#include "blood.gdshaderinc"

instance uniform float age = 0.0;
instance uniform float radius = 1.0;
instance uniform bool orbital = false;
instance uniform bool whole_body = false;
instance uniform vec3 jet_axis = vec3(0.0, 0.0, 1.0);
instance uniform vec3 tear_a = vec3(0.0);
instance uniform vec3 tear_b = vec3(0.0);
varying flat vec4 state;

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	float id = float(INSTANCE_ID);
	bool mist = seed.x < 0.25;
	bool spurt = seed.x > 0.75;
	// A few adjacent tears give way after the initial pressure impulse.
	// Use an independent sequence so all three emit mist, drops and jets.
	float site = fract(id * 0.56984);
	bool late = whole_body && site >= 0.57;
	vec3 offset = !late ? vec3(0.0) : site < 0.79 ? tear_a : tear_b;
	float delay = seed.w * (spurt ? 0.092 : 0.24) + (late ? (site < 0.79 ? 1.11 : 1.29) : 0.0);
	float t = max(age - delay, 0.0);
	float variation = fract(id * 0.87641 + 0.18);
	float life = min(t / (mist ? 1.12 : 1.55 + variation * 0.75), 1.0);
	float speed = (spurt ? 1.82 : mist ? 0.68 : 1.27) * (0.61 + 0.89 * seed.z);
	vec3 axis = late ? normalize(vec3(sign(offset.x) * 0.68, 0.07, 0.86)) : jet_axis;
	vec3 side = normalize(cross(axis, abs(axis.y) > 0.95 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0)));
	vec3 up = cross(axis, side);
	float angle = seed.y * 6.2831853;
	// Higher pressure produces narrower streams. Lower pressure releases
	// larger droplets in a broad fan and leaves a translucent, slower mist.
	float spread = spurt ? 0.22 + 0.59 * variation : 0.81 + 1.94 * variation;
	vec3 dir = normalize(axis + spread * (cos(angle) * side + sin(angle) * up));
	vec3 velocity = mat3(MODELVIEW_MATRIX) * dir * speed;
	float drag = orbital ? 1.0 : 1.0 + t * (mist ? 1.8 : 0.32);
	vec3 fall = mat3(VIEW_MATRIX) * vec3(0.0, orbital ? 0.0 : (mist ? -0.10 : -0.72), 0.0);
	vec3 center = (MODELVIEW_MATRIX * vec4(offset * radius, 1.0)).xyz;
	center += radius * (velocity * t / drag + fall * t * t * 0.5);
	vec2 along = normalize((velocity / (drag * drag) + fall * t).xy + vec2(0.0001));
	vec2 q = UV * 2.0 - 1.0;
	float width = mist ? (0.08 + life * 0.35) : (0.016 + 0.046 * variation) * (1.0 - life * 0.38);
	if (whole_body) {
		width *= mist ? 0.83 : 0.75;
	}
	float stretch = mix(spurt ? 4.5 : 1.90, 1.0, smoothstep(0.0, 0.27, life));
	center.xy += radius * width * (along * q.y * (mist ? 1.0 : stretch) + vec2(along.y, -along.x) * q.x);
	float fade = smoothstep(0.0, 0.022, t) * (1.0 - smoothstep(0.53, 1.0, life));
	fade *= smoothstep(0.08 * radius, 0.55 * radius, -center.z);
	state = vec4(seed.x, variation, life, fade);
	POSITION = fade > 0.001 ? PROJECTION_MATRIX * vec4(center, 1.0) : vec4(0.0, 0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	vec4 fluid = state.x < 0.25 ? blood_mist(p, state.y, state.z) : blood_bead(p, state.y, state.z);
	ALBEDO = OUTPUT_IS_SRGB ? pow(fluid.rgb, vec3(1.0 / 2.2)) : fluid.rgb;
	ALPHA = fluid.a * state.w * (state.x < 0.25 ? 0.45 : 1.0);
}
