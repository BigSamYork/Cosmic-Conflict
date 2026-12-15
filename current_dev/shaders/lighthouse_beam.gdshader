shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, fog_disabled, depth_draw_never;
#include "arrival_curve.gdshaderinc"

global uniform float ground_time;
global uniform float ground_motion;
uniform float effect_opacity = 1.0;
uniform float extinction = 0.0;

varying float projected;
varying float radial_position;
varying float reach;
varying float distance_to_eye;

void vertex() {
	// Integrate a soft transverse slice of the cone on a single quad. A
	// closed translucent tube would double its brightness at grazing angles.
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	float angle = 0.79 * ground_time + MODEL_MATRIX[3].x * 0.127;
	vec3 axis = vec3(cos(angle), 0.0, sin(angle));
	vec3 wing = cross(axis, normalize(eye + vec3(0.0, 0.0001, 0.0)));
	projected = length(wing);
	wing /= max(projected, 0.0001);
	reach = UV.x;
	float radius = 0.82 + reach * 4.68;
	radial_position = (UV.y * 2.0 - 1.0) * radius;
	vec3 p = axis * (0.94 + 54.0 * reach) + wing * radial_position;
	distance_to_eye = length(p - eye);
	VERTEX = arrival_local_position(p, MODEL_MATRIX);
}

void fragment() {
	float width = 0.82 + reach * 4.68;
	float side = radial_position / width;
	float scatter = exp(-4.2 * side * side) * (1.0 - smoothstep(0.72, 1.0, abs(side)));
	float loss = exp(-extinction * distance_to_eye) * (1.0 - smoothstep(0.38, 1.0, reach));
	float mist = smoothstep(0.00016, 0.00242, extinction);
	float density = mist * projected * scatter * loss / width;
	ALBEDO = vec3(1.0, 0.82, 0.57);
	ALPHA = 0.31 * density * effect_opacity * ground_motion;
}
