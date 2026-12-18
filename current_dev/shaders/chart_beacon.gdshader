shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform float scale_factor = 1.0;
uniform float overview = 0.0;
varying vec4 tint;

void vertex() {
	tint = COLOR;
	vec3 pos = (MODELVIEW_MATRIX * vec4(0,0,0,1)).xyz;
	pos.xy += VERTEX.xy * scale_factor * mix(0.27 + overview * .4, 1.0, tint.a);
	POSITION = PROJECTION_MATRIX * vec4(pos, 1.0);
}

void fragment() {
	vec2 p = 2. * UV - 1.;
	float d = length(p);
	float disc = 1. - smoothstep(.125,.195,d);
	float halo = exp(-6.5*d) + .08 * (1. - smoothstep(.1,1.,d));
	float ray = .16 * max(0.,1. - d) * exp(-min(abs(p.x),abs(p.y))*58.);
	vec3 close = tint.rgb * (1.08 + .22 * disc) + disc * vec3(.22);
	ALBEDO = mix(close, tint.rgb * .81, overview);
	ALPHA = tint.a * min(1., disc + halo + ray) * (1. - smoothstep(.88,1.,d));
}
