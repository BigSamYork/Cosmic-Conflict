shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

uniform float effect_opacity = 1.0;
uniform float activity = 0.0;
uniform float flow_amount = 0.0;
uniform float flow_time = 0.0;
varying vec3 bed;

void vertex() {
	bed = VERTEX;
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	bool pool = UV.y < -0.5;
	float center = 1.0 - abs(UV.x * 2.0 - 1.0);
	float grit = plume_noise(bed.xz * 15.71 + bed.y * 2.7);
	float deposit = plume_noise(bed.xz * 3.62 + bed.y * 1.3);
	float toes = pool ? 1.0 : smoothstep(-0.07, 0.065, flow_amount - UV.y + 0.07 * (deposit - 0.34));
	float heat = (0.065 + 0.935 * activity) * toes;
	float border = smoothstep(0.04, 0.68, center + 0.33 * (deposit - 0.5));
	// Liquid advects, the scorched rock beneath it stays fixed. Drag at
	// the channel margins shears the cooling rafts apart near the centre.
	float speed = 0.35 + 0.51 * smoothstep(0.14, 0.98, center);
	vec2 stone = vec2(dot(bed.xz, vec2(0.33, -0.23)) + UV.x * 2.41, UV.y * 23.0);
	vec2 p = pool ? bed.xz * 3.29 : stone;
	p.y -= flow_time * speed;
	float large = plume_noise(p * 1.16);
	float fine = plume_noise(p * vec2(2.6, 3.1) + 0.81 * large);
	float fracture = abs(0.61 * large + 0.39 * fine - 0.479 + 0.077 * (grit - 0.5));
	float opening = 1.0 - smoothstep(0.018, 0.125, fracture);
	float raft = smoothstep(0.48, 0.65, fine * 0.4 + large * 0.6);
	float radiant = heat * border * (0.47 + opening * 0.47 - raft * 0.33 + 0.143 * (grit - 0.5));
	float pressure = pool ? 0.28 : 0.0;
	float white = smoothstep(0.64, 0.993, radiant + pressure);
	vec3 crust = mix(vec3(0.106, 0.086, 0.092), vec3(0.228, 0.149, 0.111), grit);
	vec3 liquid = mix(vec3(0.932, 0.244, 0.057), vec3(1.0, 0.824, 0.395), white);
	vec3 color = mix(crust, liquid, smoothstep(0.073, 0.812, radiant + pressure * activity));
	ALBEDO = palette_to_output(color);
	EMISSION = palette_to_output(liquid) * (0.112 + 0.462 * white) * radiant;
	ALPHA = effect_opacity * (pool ? 1.0 : smoothstep(0.0, 0.354, center + 0.107 * (grit - 0.5)));
}
