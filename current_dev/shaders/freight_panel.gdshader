shader_type spatial;
render_mode cull_disabled;

uniform sampler2D steel : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D wear : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stencil : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform vec3 enamel : source_color = vec3(0.22, 0.42, 0.52);

void fragment() {
	vec3 orm = texture(wear, UV).rgb;
	vec3 metal = texture(steel, UV).rgb;
	vec4 ink = texture(stencil, UV2);
	float marking = FRONT_FACING ? ink.a : 0.0;
	vec3 paint = mix(enamel * (0.53 + metal.r), metal, orm.b);
	vec3 lettering = mix(vec3(0.89), ink.rgb, smoothstep(0.08, 0.38, ink.r));
	ALBEDO = mix(paint, lettering, marking) * COLOR.r;
	ROUGHNESS = mix(orm.g, 0.78, marking);
	METALLIC = orm.b * (1.0 - marking);
	NORMAL_MAP = texture(relief, UV).rgb;
	NORMAL_MAP_DEPTH = 0.65;
}
