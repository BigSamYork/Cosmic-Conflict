shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;

uniform sampler2D weather_map : repeat_enable, filter_linear_mipmap;
uniform float motion = 0.0;
uniform float side = 1.0;
uniform float amount = 30.0;
varying float age;
varying vec2 offset;
varying float spin;

void vertex() {
	float i = float(INSTANCE_ID);
	float seed = fract(i * 0.6180339 + side * 0.34);
	age = fract(i / amount + 0.038 * seed + motion * (0.425 + seed * 0.066));
	float spread = age * (0.18 + age);
	float bloom = age * age;
	vec3 flow = vec3(side * (1.0 - exp(-3.56 * age)) * 2.95, 5.53 * bloom - 1.62 * age, 0.73 * age - 1.9 * bloom);
	flow += vec3(sin(i + motion * 0.48), sin(i * 3.1), cos(i * 2.309)) * spread * 0.49;
	float size = (0.181 + sqrt(age) * 0.81 + age * 2.61) * (0.82 + 0.54 * seed);
	vec4 center = MODELVIEW_MATRIX * vec4(flow, 1.0);
	center.xy += VERTEX.xy * size;
	POSITION = PROJECTION_MATRIX * center;
	offset = vec2(seed * 0.88, i * 0.171);
	spin = seed * 5.34 + 1.7 * age * side;
}

void fragment() {
	vec2 p = UV - 0.5;
	vec2 uv = mat2(vec2(cos(spin), sin(spin)), vec2(-sin(spin), cos(spin))) * p;
	vec2 field = texture(weather_map, offset + uv * vec2(0.058, 0.116) + age * 0.021).rg;
	float density = dot(field, vec2(0.55, 0.45));
	float r = length(p) + 0.32 * (0.5 - density);
	float reach = (1.0 - smoothstep(0.06, 0.403, r)) * smoothstep(0.001, 0.034, age);
	float cloud = reach * smoothstep(0.19, 0.64, density) * (1.0 - smoothstep(0.09, 0.98, age));
	vec3 tone = mix(vec3(0.195, 0.248, 0.301), vec3(0.77, 0.778, 0.756),
		clamp(0.27 - p.y * 0.76 + density * 0.42, 0.0, 1.0));
	ALBEDO = OUTPUT_IS_SRGB ? pow(tone, vec3(0.4545)) : tone;
	ALPHA = cloud * (0.272 - age * 0.16);
}
