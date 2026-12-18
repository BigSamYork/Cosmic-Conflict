shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;

uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float top = 0.;
uniform bool still = false;

void fragment() {
	// The extra width surrounds the bar during camera parallax.
	vec2 uv = vec2((UV.x - .5) * 1.6 + .5, mix(top, 1., UV.y));
	float edge = max(0., abs(uv.x - .5) - .5);
	uv.x = 1. - abs(1. - abs(uv.x));
	vec3 c = texture(paint, uv).rgb;
	if (!still && top == 0.) {
		float light = .017 * sin(TIME * 1.32) + .008 * sin(TIME * 5.21);
		c += c * light * smoothstep(.2, .85, c.r);
		// Dock beacons blink outside the windows.
		vec2 p = uv * vec2(2022., 778.);
		float distance_to_lamp = min(length(p - vec2(1490., 274.)), length(p - vec2(900., 177.)));
		float flash = smoothstep(.86, .99, cos(TIME * 2.1));
		c += vec3(1., .24, .09) * flash * exp(-distance_to_lamp * .19);
	}
	ALBEDO = c * (1. - .7 * smoothstep(.0, .12, edge));
}
