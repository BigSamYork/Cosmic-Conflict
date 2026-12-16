shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
#include "blood.gdshaderinc"

global uniform float graphics_tier;
instance uniform float breach_time = 0.0;
instance uniform float opened_at = 0.0;
instance uniform bool organic = false;
instance uniform bool orbital = false;
instance uniform bool ruptured = false;
instance uniform float pressure = 1.0;
instance uniform float heart_phase = -1.0;
instance uniform vec3 jet_axis = vec3(0.0, 0.0, 1.0);
instance uniform vec3 opening = vec3(0.0);
varying flat vec4 state; // Local lifetime, seed, role and attenuation

void vertex() {
	float seed = INSTANCE_CUSTOM.x;
	float noise = INSTANCE_CUSTOM.y;
	float age = max(0.0, breach_time - opened_at);
	vec3 axis = normalize(mat3(MODELVIEW_MATRIX) * jet_axis);
	vec3 center = (MODELVIEW_MATRIX * vec4(opening, 1.0)).xyz;
	vec3 side = normalize(cross(jet_axis, abs(jet_axis.y) > 0.95 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0)));
	vec3 fan = mat3(MODELVIEW_MATRIX) * (side * cos(seed * 31.7) + cross(side, jet_axis) * sin(seed * 31.7));
	vec2 q = UV * 2.0 - 1.0;
	float life = 0.0;
	float role = 0.0;
	float opacity = 1.0;
	if (organic) {
		// The base stays wet. The first narrow jet starts at that point and
		// follows the heartbeat, then breaks into independently moving drops.
		float beat = heart_phase >= 0.0 ? heart_phase - 0.24 : age * 0.76;
		float pulse = pow(max(cos(beat * 6.283), 0.0), 7.0);
		float head = 0.34 + 0.66 * pressure;
		if (INSTANCE_ID == 0) {
			center.xy += q * (0.22 + 0.14 * head + 0.06 * pulse);
		} else if (INSTANCE_ID == 1) {
			role = 1.0;
			float reach = (0.45 + pulse * 1.7) * head;
			vec2 along = normalize(axis.xy + vec2(0.0001));
			float width = (0.096 + 0.025 * pulse) * (1.0 - 0.52 * UV.y);
			center += axis * (reach * UV.y);
			center.xy += vec2(along.y, -along.x) * width * q.x;
			center += mat3(VIEW_MATRIX) * vec3(0.0, orbital ? 0.0 : -0.08 * UV.y * UV.y, 0.0);
		} else {
			role = 2.0;
			float delay = mix(noise * 0.23, seed * 0.93, pressure);
			float elapsed = beat - delay;
			life = fract(heart_phase >= 0.0 ? elapsed : max(0.0, elapsed));
			float push = (2.0 + 4.9 * pressure) * (0.65 + 0.35 * seed);
			vec3 velocity = axis * push + fan * (0.28 + 1.34 * noise) * head;
			vec3 gravity = mat3(VIEW_MATRIX) * vec3(0.0, orbital ? 0.0 : -6.4, 0.0);
			center += velocity * life + gravity * life * life;
			vec2 along = normalize(velocity.xy + 2.0 * life * gravity.xy + vec2(0.0001));
			float width = (0.077 + noise * 0.11) * (0.85 + pressure * 0.44) * (1.0 - 0.42 * life);
			float stretch = 1.0 + 2.8 * (1.0 - smoothstep(0.08, 0.45, life));
			center.xy += (vec2(along.y, -along.x) * q.x + along * q.y * stretch) * width;
			opacity = smoothstep(0.0, 0.054, life) * (1.0 - smoothstep(0.48, 1.0, life));
		}
	} else if (INSTANCE_ID == 0) {
		float glint = (ruptured ? 0.41 : 0.52) + 0.23 * exp(-age * 2.7);
		center.xy += q * glint;
	} else {
		role = 2.0;
		float lag = float(INSTANCE_ID - 1) / 13.0;
		life = fract(max(0.0, age * (0.47 + 0.11 * noise) - lag));
		float distance_out = (orbital ? 7.3 : 3.8) * (0.73 + 0.48 * noise) * life;
		vec3 swirl = fan * (0.29 + 0.85 * seed) * sin(life * 5.8 + noise * 4.5) * life;
		vec3 rise = mat3(VIEW_MATRIX) * vec3(0.0, orbital ? 0.0 : 5.0 * life * life, 0.0);
		center += axis * distance_out + swirl + rise;
		float width = (0.24 + life * (1.3 + seed)) * (ruptured ? 1.53 : 0.91);
		center.xy += q * width;
		opacity = smoothstep(0.0, 0.072, life) * (1.0 - smoothstep(0.38, 1.0, life));
	}
	if (graphics_tier < 0.5 && INSTANCE_ID >= 9) {
		opacity = 0.0;
	}
	opacity *= smoothstep(0.36, 2.3, -center.z);
	state = vec4(life, seed, role, opacity);
	POSITION = opacity > 0.001 || role == 1.0 ? PROJECTION_MATRIX * vec4(center, 1.0) : vec4(0.0, 0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float life = state.x;
	vec4 result;
	if (organic) {
		if (state.z == 1.0) {
			float radius = abs(p.x + 0.14 * sin(UV.y * 7.0 + breach_time * 5.3));
			float shine = exp(-abs(p.x + 0.36) * 22.0);
			vec3 color = mix(vec3(0.050, 0.001, 0.002), vec3(0.30, 0.009, 0.006), radius);
			color += vec3(0.24, 0.16, 0.13) * shine;
			result = vec4(color, (1.0 - smoothstep(0.52, 0.92, radius)) * (1.0 - smoothstep(0.79, 1.0, UV.y)));
		} else {
			result = blood_bead(p, state.y, life);
		}
	} else if (state.z == 0.0) {
		float r = dot(p, p);
		float heat = exp(-r * 9.2) * (0.86 + 0.14 * sin(breach_time * 17.2));
		vec3 color = mix(vec3(0.26, 0.053, 0.017), vec3(1.23, 0.78, 0.32), heat);
		result = vec4(color, exp(-r * 5.1) * (ruptured ? 0.71 : 1.0));
	} else {
		vec2 gas = plume(p, state.y, life);
		vec3 soot = mix(vec3(0.018, 0.018, 0.021), vec3(0.22, 0.24, 0.26), gas.y);
		float heat = exp(-life * 11.0) * gas.x;
		result = vec4(soot + vec3(1.0, 0.36, 0.058) * heat, gas.x * (ruptured ? 0.96 : 0.79));
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(result.rgb, vec3(1.0 / 2.2)) : result.rgb;
	ALPHA = result.a * state.w;
}
