shader_type spatial;
render_mode cull_disabled, depth_draw_never, unshaded;
uniform float seconds;
uniform bool jet = false;
uniform bool bubble = false;
varying vec3 local_point;

void vertex() {
	local_point = VERTEX;
}

void fragment() {
	if (bubble) {
		float edge = pow(1.0 - abs(dot(NORMAL, VIEW)), 1.6);
		float sparkle = smoothstep(0.77,0.94, dot(NORMAL, normalize(vec3(-0.34,0.48,0.7))));
		ALBEDO = mix(vec3(0.057,0.42,0.52), vec3(0.75,1.0,1.0), edge + sparkle);
		ALPHA = clamp(0.31 + 0.63 * edge + sparkle,0.0,1.0);
	} else if (jet) {
		float ripple = sin(51.0 * UV.y - 29.0 * seconds + 3.0 * sin(20.0 * UV.x));
		float caustic = pow(abs(sin(14.0 * UV.x + 0.42 * ripple)), 8.0);
		ALBEDO = mix(vec3(0.031,0.19,0.26), vec3(0.74,0.98,1.0), caustic);
		ALPHA = 0.31 + caustic * 0.41;
	} else {
		vec2 p = local_point.xz;
		vec2 q = max(abs(p) - vec2(0.18,0.117), vec2(0.0));
		if (length(q) > 0.047) { discard; }
		float d = length(p + vec2(0.154, 0.083));
		float ripple = 0.5 + 0.5 * cos(335.0 * d - 22.0 * seconds + 0.22 * sin(91.0 * p.y + seconds));
		float crest = pow(ripple, 8.0) * exp(-d * 17.0) * 0.61;
		ALBEDO = vec3(0.021,0.154,0.19) + vec3(0.94,0.87,0.67) * crest;
		ALPHA = 0.36 + crest * 0.48;
	}
}
