shader_type canvas_item;
render_mode unshaded;

// A momentary reflection around the canopy rim. The colour and envelope
// come from the same hull or deflector event as the cockpit lighting.
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float pulse = COLOR.a;
	vec2 side = abs(p);
	float radial = length(side * side);
	float shoulder = smoothstep(0.41 + 0.17 * (1.0 - pulse), 1.2, radial);
	float lip = smoothstep(0.72, 1.14, radial);
	float glint = 0.73 + 0.19 * side.x - 0.085 * p.y;
	COLOR.rgb = mix(COLOR.rgb, vec3(1.0), 0.19 * lip);
	COLOR.a = (0.34 * shoulder + 0.16 * lip) * glint * pulse;
}
