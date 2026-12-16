shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

#include "plume.gdshaderinc"
#include "palette.gdshaderinc"

instance uniform float age = 0.0;
instance uniform float radius = 1.0;
instance uniform bool orbital = false;
varying flat vec4 state; // Family, turbulence, local age and visibility

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	bool smoke = seed.x > 0.25 && seed.x < 0.75;
	bool spark = seed.x > 0.75;
	float variation = fract(0.44 + float(INSTANCE_ID) * 0.56984);
	float delay = seed.w * (smoke ? 0.86 : spark ? 0.34 : 0.57) + (smoke ? 0.062 : 0.0);
	float t = max(0.0, age - delay);
	float duration = smoke ? 2.84 : spark ? 0.78 + 0.68 * variation : 1.03;
	if (orbital && !spark) {
		duration *= smoke ? 0.69 : 0.82;
	}
	float life = min(t / duration, 1.0);
	float angle = seed.y * 6.283185;
	float z = 2.0 * seed.z - 1.0;
	vec3 dir = vec3(vec2(cos(angle), sin(angle)) * sqrt(max(0.0, 1.0 - z*z)), z);
	dir = mat3(MODELVIEW_MATRIX) * dir;
	vec3 up = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0);
	vec3 center = MODELVIEW_MATRIX[3].xyz;
	vec2 q = UV * 2.0 - 1.0;
	if (spark) {
		float speed = 1.38 + 1.77 * fract(variation * 2.98 + seed.w);
		float drag = orbital ? 1.0 : 1.0 + 0.31 * t;
		vec3 fall = orbital ? vec3(0.0) : -up * 0.42;
		center += radius * (dir * speed * t / drag + fall * 0.5 * t * t);
		vec2 velocity = (dir * speed / (drag * drag) + fall * t).xy;
		vec2 along = normalize(velocity + vec2(0.0001));
		float width = (0.014 + 0.016 * variation) * (1.0 - 0.57 * life);
		float length_q = width + 0.056 * length(velocity) * (1.0 - life);
		center.xy += radius * (along * q.y * length_q + vec2(along.y,-along.x) * q.x * width);
	} else {
		float speed = 0.33 + variation * 0.71;
		float distance_out = orbital ? t * speed * 1.3 : (1.0 - exp(-t * 3.0)) * speed;
		// Air slows the burning pockets. In vacuum the vapour expands
		// ballistically, without the rising column or a buoyant flame.
		float lift = orbital ? 0.0 : (smoke ? 0.21 : 0.10) * t * t;
		center += radius * (dir * distance_out + up * lift);
		float extent = smoke ? 0.23 + life * 0.97 : 0.17 + 0.47 * sin(3.14159 * pow(life, 0.76));
		extent *= 0.80 + 0.43 * seed.z;
		center.xy += radius * q * extent * vec2(0.74 + 0.47 * variation, 1.0);
	}
	float fade = (1.0 - smoothstep(smoke ? 0.37 : 0.55, 1.0, life)) * smoothstep(0.0, 0.034, t);
	if (INSTANCE_ID == 0) {
		fade = 1.0 - smoothstep(0.25, 1.0, life);
	}
	fade *= smoothstep(0.06 * radius, 0.62 * radius, -center.z);
	state = vec4(seed.x, variation, life, fade);
	POSITION = fade > 0.001 ? PROJECTION_MATRIX * vec4(center, 1.0) : vec4(0.0, 0.0, 0.0, 1.0);
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float life = state.z;
	vec3 color;
	float coverage;
	if (state.x > 0.75) {
		// A short white-hot cap trails off to a much thinner cooling ember.
		float d = dot(q, q);
		float heat = exp(-1.42 * life - 1.8 * (1.0 - q.y) - d * 0.85);
		color = mix(vec3(0.44,0.034,0.004), vec3(2.42,1.46,0.62), min(heat * 2.7, 1.0));
		coverage = exp(-d * 2.4) * (1.0 - smoothstep(0.62, 1.0, d));
	} else {
		vec2 gas = plume(q, state.y, life * 1.53);
		if (state.x < 0.25) {
			float field = plume_noise(q * 12.2 + gas.y * 4.3 + state.y * 21.0 - life * 1.1);
			float burn = (1.0 - smoothstep(0.075, 0.89, life)) * (0.08 + 1.07 * gas.x + 0.25 * gas.y + 0.37 * field);
			vec3 char = vec3(0.106, 0.033, 0.016) * (0.34 + 0.91 * gas.y);
			color = mix(char, vec3(0.81,0.089,0.011), smoothstep(0.17, 0.81, burn));
			color = mix(color, vec3(1.88,1.32,0.75), smoothstep(0.53, 1.40, burn));
			color *= 0.46 + 0.71 * gas.y + 0.32 * field;
			coverage = min(1.0, gas.x * 1.85);
		} else {
			float scatter = pow(gas.y, 2.0) * (0.38 + 0.62 * (1.0 - gas.x));
			color = vec3(0.008,0.010,0.014) + vec3(0.18,0.20,0.21) * scatter;
			color += vec3(0.91,0.24,0.050) * gas.y * exp(-age * 2.36);
			coverage = gas.x * (orbital ? 0.48 : 0.88);
		}
	}
	color = highlight_rolloff(color);
	ALBEDO = OUTPUT_IS_SRGB ? pow(color, vec3(1.0 / 2.2)) : color;
	ALPHA = coverage * state.w;
}
