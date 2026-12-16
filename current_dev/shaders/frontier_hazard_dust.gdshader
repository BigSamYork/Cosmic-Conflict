shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "arrival_curve.gdshaderinc"
#include "palette.gdshaderinc"
#include "plume.gdshaderinc"

uniform float effect_opacity = 1.0;
uniform float elapsed = 0.0;
uniform bool terrain = false;
uniform vec2 tread = vec2(0.0);
varying vec2 sole;
varying float clearance;
varying flat vec3 state;

void vertex() {
	float seed = fract(float(INSTANCE_ID) * 0.618034);
	vec3 world = arrival_world_position(MODEL_MATRIX[3].xyz);
	vec3 center = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	vec2 dimensions = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	vec2 p = UV * 2.0 - 1.0;
	float angle = 0.153 * sin(seed * 17.7 + 1.21 * elapsed);
	vec2 offset = vec2(p.x + p.y * angle, -p.y + p.x * angle) * dimensions;
	clearance = 1.0;
	sole = vec2(100.0);
	if (terrain) {
		offset *= 2.0;
		vec3 up = normalize(MODEL_MATRIX[1].xyz);
		vec3 world_offset = mat3(INV_VIEW_MATRIX) * vec3(offset, 0.0);
		clearance = (INSTANCE_CUSTOM.x + dot(up, world_offset)) / max(0.24, dimensions.y);
		if (tread.x > 0.0) {
			vec3 across = normalize(MODEL_MATRIX[0].xyz);
			vec3 along = normalize(MODEL_MATRIX[2].xyz);
			sole = INSTANCE_CUSTOM.yz + vec2(dot(across, world_offset), dot(along, world_offset));
		}
	}
	center.xy += offset;
	state = vec3(seed, smoothstep(0.4, 3.68, -center.z), 0.83 + 0.47 * seed);
	POSITION = PROJECTION_MATRIX * vec4(center, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	vec2 cloud = plume(p, state.x, elapsed * state.z * 0.544);
	float dust = 0.69 + 0.431 * cloud.y - 0.113 * cloud.x;
	vec3 shade = COLOR.rgb * dust;
	if (tread.x > 0.0) {
		// Suppress any abrupt billboard intersection with the loaded shoe.
		vec2 distance_to_foot = abs(sole) - tread;
		float edge = max(distance_to_foot.x, distance_to_foot.y);
		float grit = plume_noise(p * 62.0 + state.x * 21.4);
		cloud.x *= smoothstep(-0.112, 0.47, edge) * (0.47 + 1.24 * grit);
		shade += vec3(0.21, 0.14, 0.091) * smoothstep(0.72, 0.97, grit);
	}
	ALBEDO = palette_to_output(shade);
	ALPHA = COLOR.a * cloud.x * state.y * effect_opacity * smoothstep(0.06, 0.84, clearance);
}
