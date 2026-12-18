shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;

global uniform vec4 pursuit_shadow;
global uniform vec3 sector_ambient;
uniform sampler2D sea_detail : repeat_enable, filter_linear_mipmap;
#include "sea_swell.gdshaderinc"
#include "tempest_wake.gdshaderinc"

varying float opacity;
varying vec3 pigment;
varying vec3 patch_uv;

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	bool jet = seed.x < 0.42;
	float side = seed.y < 0.5 ? -1.0 : 1.0;
	float life = fract(seed.z + wave_time / (0.49 + seed.w * 0.66));
	float arc = 4.0 * life * (1.0 - life);
	float force = wake_drive.x;
	float start = jet ? 25.0 + 9.0 * seed.x : mix(-15.0, 6.0, fract(seed.y * 8.0));
	float z = start + life * (jet ? 25.0 : 18.0) * (0.6 + 0.65 * seed.w) * force;
	float x = jet ? 13.6 + (seed.x - 0.21) * (10.0 + 10.0 * life)
		: wake_beam(start) + 3.7 * (seed.x - 0.7) + life * (6.8 + seed.w * 3.9) * force;
	vec2 q = vec2(x * side, z);
	vec2 p = mat2(vec2(pursuit_shadow.w, -pursuit_shadow.z), pursuit_shadow.zw) * q;
	vec3 gradient;
	vec3 offset = sea_swell(pursuit_shadow.xy + p, gradient);
	float throw_height = (0.28 + 2.4 * seed.w * seed.w) * (jet ? 0.64 : 1.0);
	float height = wake_lift(q) + throw_height * arc * force - 0.19;
	vec3 point = vec3(p.x, height, p.y) + offset;
	vec3 view = (MODELVIEW_MATRIX * vec4(point, 1.0)).xyz;
	float mist = step(0.74, fract(seed.y * 19.0));
	float radius = mix(0.05 + 0.13 * seed.x, 1.35 + 3.2 * life, mist);
	view.xy += VERTEX.xy * radius * vec2(1.25, 0.76 + 0.28 * seed.w);
	POSITION = PROJECTION_MATRIX * vec4(view, 1.0);
	VERTEX = point;
	opacity = mix(0.86, 0.24, mist) * smoothstep(0.0, 0.12, life) * (1.0 - smoothstep(0.34, 1.0, life)) * force;
	pigment = vec3(0.58, 0.69, 0.73) * (0.48 + 0.69 * seed.w) * sector_ambient;
	patch_uv = vec3(seed.xy + UV * 0.38 + vec2(life * 0.12, 0.0), mist);
}

void fragment() {
	vec2 uv = UV * 2.0 - 1.0;
	float mask = max(0.0, 1.0 - dot(uv, uv));
	vec4 noise = texture(sea_detail, patch_uv.xy);
	mask *= mix(1.0, smoothstep(0.15, 0.84, noise.a * 0.72 + noise.b * 0.65), patch_uv.z);
	ALBEDO = OUTPUT_IS_SRGB ? pow(pigment, vec3(1.0 / 2.2)) : pigment;
	ALPHA = opacity * mask;
}
