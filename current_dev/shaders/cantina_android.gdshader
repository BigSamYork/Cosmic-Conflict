shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
uniform sampler2D room : source_color, filter_linear_mipmap;
uniform sampler2D steel : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D wear : repeat_enable, filter_linear_mipmap;
uniform float voice;
uniform vec3 livery : source_color;
uniform bool home = false;
varying vec2 plate;

void vertex() {
	plate = (VERTEX.xy + VERTEX.z * vec2(.56, -.48)) * .0041;
}

void fragment() {
	vec3 grain = texture(wear, plate).rgb;
	vec3 n = normalize(NORMAL - vec3(dFdx(grain.b), dFdy(grain.b), 0.) * .27);
	if (n.z < 0.) { n = -n; }
	float metal = smoothstep(.18, .30, UV.x);
	vec3 scratch = texture(steel, plate * 1.6).rgb;
	vec3 reflected = reflect(-VIEW, n);
	vec3 scene = textureLod(room, vec2(.38, .46) + reflected.xy * vec2(.35, -.39), 2.4).rgb;
	if (OUTPUT_IS_SRGB) {
		scratch = pow(scratch, vec3(2.2));
		scene = pow(scene, vec3(2.2));
	}
	float edge = pow(1. - abs(n.z), 3.);
	float key = max(0., dot(n, normalize(vec3(-.65, .84, .25))));
	float strip = pow(max(0., 1. - abs(reflected.y - .52)), 27.);
	vec3 pigment = mix(COLOR.rgb, scratch, .08 + .52 * smoothstep(.63, .92, grain.b));
	if (!home && UV.x < .17) {
		pigment = mix(pigment, livery * (.22 + .78 * COLOR.r), .62);
	}
	pigment *= (.78 + grain.b * .44) * (1. - .62 * grain.g);
	vec3 col = pigment * (.15 + key * vec3(1.16,.93,.71) + vec3(.23,.49,.81) * max(0., n.x));
	col += scene * (.034 + .26 * metal + .41 * edge);
	col += vec3(1.,.83,.57) * strip * (.16 + metal * .57);
	col += vec3(.39,.8,1.) * edge * max(0.,n.x);
	if (UV.x > .84) { col = COLOR.rgb * (UV.x > .92 ? .26 + 2.3 * voice : 1.65); }
	if (!home && UV.x > .84) { col = mix(col, livery * (UV.x > .92 ? .26 + 2.3 * voice : 1.65), .62); }
	ALBEDO = OUTPUT_IS_SRGB ? pow(col, vec3(.455)) : col;
}
