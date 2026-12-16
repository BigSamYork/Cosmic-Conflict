shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled;
#include "radiance.gdshaderinc"

uniform vec4 exhaust_color = vec4(1.0, 0.17, 0.025, 1.0);
uniform float flight_age = 0.0;
uniform int style = 0;
uniform bool compact = false;
uniform float power = 1.0;
varying flat vec3 sample_data;

void vertex() {
	// Overlap elongated optical samples along the actual jet. Fixed stations
	// keep the nozzle sealed while turbulence advects through the plume.
	float t = INSTANCE_CUSTOM.r;
	float seed = INSTANCE_CUSTOM.g;
	float angle = 6.28318 * seed + flight_age * (3.9 + seed);
	float spread = style == 0 ? 0.13 : 0.36;
	vec2 eddy = vec2(cos(angle), sin(angle)) * t * t * spread;
	float z = 0.07 + t * 4.9;
	vec3 p = (MODELVIEW_MATRIX * vec4(eddy, z, 1.0)).xyz;
	vec3 axis = MODELVIEW_MATRIX[2].xyz;
	float projected = length(axis.xy);
	float scale = length(MODELVIEW_MATRIX[0].xyz);
	vec2 along = projected > 0.00001 ? axis.xy / projected : vec2(0.0, 1.0);
	vec2 across = vec2(-along.y, along.x);
	float width = 0.31 + t * (style == 0 ? 0.36 : 1.0);
	if (style == 2) {
		width *= 0.63;
	}
	if (compact) {
		// Skirmisher ports produce a short, confined thrust cone. Keep
		// adjacent optical samples overlapping as the stream pinches off.
		width *= mix(1.0, 0.19, smoothstep(0.0, 0.97, t));
	}
	float radius = width * scale;
	vec2 q = UV * 2.0 - 1.0;
	float half_length = radius + projected * (style == 2 && !compact ? 0.39 : 0.58);
	p.xy += q.x * across * radius + q.y * along * half_length;
	float end_on = abs(normalize(axis).z);
	float density = 1.0 / (1.0 + 2.3 * pow(end_on, 5.0));
	density *= smoothstep(0.4, 2.4, -p.z) * (0.35 + 0.65 * smoothstep(0.0, 0.07, flight_age));
	sample_data = vec3(t, seed, density * power);
	POSITION = PROJECTION_MATRIX * vec4(p, 1.0);
}

void fragment() {
	float t = sample_data.x;
	float seed = sample_data.y;
	vec2 q = UV * 2.0 - 1.0;
	float eddy = sin(q.x * 4.0 + seed * 13.0 + flight_age * 3.7)
		* sin(q.y * 4.8 + t * 15.0 - flight_age * 12.0);
	q.x += eddy * t * 0.22;
	float r2 = dot(q, q);
	float fade = (1.0 - t) * (1.0 - t);
	vec3 tint = exhaust_color.rgb;
	vec3 energy;
	if (style == 0) {
		float jet = exp(-r2 * 4.2) * (0.81 + eddy * 0.19);
		float core = exp(-r2 * 6.0 - 9.0 * t);
		vec3 color = mix(tint, vec3(0.92, 0.93, 0.94), 0.74 * core);
		energy = color * (jet + core) * fade;
	} else if (style == 1) {
		float vapor = exp(-r2 * (3.7 + 0.6 * eddy));
		float frost = exp(-r2 * 6.4 - 8.0 * t);
		energy = mix(tint, vec3(0.63, 0.81, 0.96), 0.55 + 0.42 * t)
			* (0.55 * vapor * (0.8 + 0.2 * eddy) * (1.0 - t) + frost);
	} else {
		float film = exp(-r2 * 4.3);
		vec2 droplet = q - vec2(0.41 * sin(seed * 27.0 + flight_age * 5.7), 0.23 * eddy);
		float beads = exp(-dot(droplet, droplet) * 38.0);
		energy = tint * (0.21 * film * (0.7 + 0.3 * eddy) + 0.22 * beads) * (1.0 - t);
	}
	ALBEDO = radiance(energy * sample_data.z);
	// Multiple transparent samples accumulate in gamma space on GL.
	float compensation = OUTPUT_IS_SRGB ? (style == 1 ? 0.61 : 0.72) : 1.0;
	ALPHA = (1.0 - smoothstep(0.64, 1.0, r2)) * compensation;
}
