shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;

uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float top = 0.;
uniform bool still = false;
uniform bool flight_cut = false;
uniform int sector = -1;

float mote(vec2 p, vec2 drift, vec2 aspect) {
	vec2 grid = (p + drift * TIME) / 42.;
	vec2 cell = floor(grid);
	float seed = fract(sin(dot(cell, vec2(17.29, 51.13))) * 8251.7);
	vec2 offset = fract(grid) - .25 - .5 * vec2(seed, fract(seed * 37.));
	return (1. - smoothstep(.01, .11, length(offset * aspect))) * seed;
}

void fragment() {
	// The extra width surrounds the bar during camera parallax.
	vec2 uv = vec2((UV.x - .5) * 1.6 + .5, mix(top, 1., UV.y));
	float edge = max(0., abs(uv.x - .5) - .5);
	uv.x = 1. - abs(1. - abs(uv.x));
	vec3 c = texture(paint, uv).rgb;
	if (flight_cut) {
		// Focus stays on the live cast; the counter remains at the focal plane.
		if (top == 0.) {
			c = texture(paint, uv, 1.72).rgb;
			float skylight = smoothstep(.24, .58, uv.x);
			float upper = 1. - smoothstep(.10, .78, uv.y);
			c *= mix(vec3(.75,.67,.57), vec3(.49,.61,.63), skylight);
			c += vec3(.017,.039,.042) * upper * skylight;
		} else {
			c *= mix(vec3(.88,.75,.65),vec3(.62,.70,.74),smoothstep(.80,.98,uv.y));
			c += vec3(.018,.079,.067) * exp(-abs(uv.y-.811)*225.);
		}
	}
	if (!still && top == 0.) {
		float light = .017 * sin(TIME * 1.32) + .008 * sin(TIME * 5.21);
		c += c * light * smoothstep(.2, .85, c.r);
		vec2 p = uv * vec2(2022., 778.);
		if (sector < 0) {
			float distance_to_lamp = min(length(p - vec2(1490., 274.)), length(p - vec2(900., 177.)));
			float flash = smoothstep(.86, .99, cos(TIME * 2.1));
			c += vec3(1., .24, .09) * flash * exp(-distance_to_lamp * .19);
		} else if (p.x > 780. && p.y > 78. && p.y < 404.) {
			// Keep drifting particles behind the mullions and the counter.
			float x = p.x + .31 * (p.y - 120.);
			float pane = smoothstep(17., 21., min(abs(x - 780.), min(abs(x - 1162.), abs(x - 1645.))));
			pane *= smoothstep(8., 11., abs(p.y - 311.));
			if (sector == 0) {
				c += pane * vec3(1., .33, .04) * mote(p, vec2(-14., 49.), vec2(2., .75));
			} else if (sector == 1) {
				c += pane * vec3(.58, .81, .96) * mote(p, vec2(18., -29.), vec2(1.3));
			} else if (sector == 2) {
				c += pane * vec3(.1, .65, .9) * exp(-.08 * abs(p.y - 206.)) * pow(max(0., cos(.011 * p.x - TIME * 1.7)), 9.);
			} else if (sector == 3) {
				c += pane * vec3(.55, .97, .16) * mote(p, vec2(7., 12.), vec2(1.)) * (.55 + .45 * sin(TIME * 2. + p.x));
			} else if (sector == 4) {
				c += pane * vec3(.24, .56, .81) * mote(vec2(p.x + p.y * .21, p.y), vec2(0., -297.), vec2(3., .49));
			} else {
				c += pane * vec3(.56, .29, .1) * mote(p, vec2(-111., 8.), vec2(.55, 2.));
			}
		}
	}
	ALBEDO = c * (1. - .7 * smoothstep(.0, .12, edge));
}
