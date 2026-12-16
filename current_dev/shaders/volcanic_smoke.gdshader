shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
uniform float effect_opacity : hint_range(0.0, 1.0) = 1.0;

uniform sampler2D density_map : repeat_disable, filter_linear_mipmap;
varying flat float turn;
varying flat float variety;
varying flat float clearance;

void vertex() {
	// Each cloud parcel faces the pilot while retaining its individual drift and scale.
	vec3 sx = MODEL_MATRIX[0].xyz;
	vec3 sy = MODEL_MATRIX[1].xyz;
	vec3 sz = MODEL_MATRIX[2].xyz;
	float width = (length(sx)+length(sz))*0.5;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(INV_VIEW_MATRIX[0].xyz * width,0.0),
		vec4(INV_VIEW_MATRIX[1].xyz * length(sy),0.0), INV_VIEW_MATRIX[2], vec4(arrival_world_position(MODEL_MATRIX[3].xyz),1.0));
	clearance = smoothstep(0.3, max(2.13, width * 2.82), -MODELVIEW_MATRIX[3].z);
	turn = float(INSTANCE_ID) * 2.39996;
	variety = fract(float(INSTANCE_ID)*0.6181);
}
void fragment() {
	vec2 c = UV-vec2(0.5);
	float a = turn;
	vec2 uv = vec2(dot(c,vec2(cos(a),-sin(a))),dot(c,vec2(sin(a),cos(a))))+0.5;
	vec2 smoke = texture(density_map, clamp(uv, vec2(0.002), vec2(0.998))).rg;
	vec2 inner = texture(density_map, clamp(c * (0.74 + 0.39 * variety) + vec2(0.432, 0.511), vec2(0.002), vec2(0.998))).rg;
	float radius = dot(c, c);
	float taper = 1.0 - smoothstep(0.121, 0.247, radius);
	float density = (smoke.r * 0.71 + inner.r * 0.29) * taper;
	float curls = 0.67 * smoke.g + 0.33 * inner.g;
	float top = 0.73 - c.y * 0.65 - c.x * 0.19;
	float scattered = 0.29 + 0.51 * curls + 0.65 * top - 0.338 * density;
	scattered += 0.27 * (1.0 - smoothstep(0.18, 0.63, density));
	ALBEDO = palette_to_output(COLOR.rgb * scattered * mix(0.83, 1.15, variety));
	ALPHA = COLOR.a * density * clearance * effect_opacity;
}
