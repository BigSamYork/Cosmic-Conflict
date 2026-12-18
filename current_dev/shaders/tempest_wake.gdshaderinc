// Power through the water and lateral offset of the older, trailing wash.
uniform vec2 wake_drive = vec2(0.0);

// Course space to metres across and abaft the hull's waterplane centre.
vec2 wake_frame(vec2 p) {
	vec2 d = p - pursuit_shadow.xy;
	vec2 aft = pursuit_shadow.zw;
	float z = dot(d, aft);
	return vec2(dot(d, vec2(aft.y, -aft.x)) - wake_drive.y * smoothstep(10.0, 132.0, z), z);
}

// Each pontoon pushes up its own crest. Beyond the shoulder the two
// crests diverge at the Kelvin half-angle, about 19.5 degrees.
float wake_beam(float z) {
	return 20.4 + 0.354 * z - 0.9 * (1.0 - smoothstep(-25.0, -8.0, z));
}

// Keep the hull response in TempestWake._lift in step with this displacement.
float wake_lift(vec2 q) {
	float d = abs(q.x) - wake_beam(q.y);
	float envelope = smoothstep(-26.0, -15.0, q.y) * (1.0 - smoothstep(0.0, 116.0, q.y));
	float crest = 1.17 * exp(-0.105 * d*d) - 0.48 * exp(-0.062 * (d+5.1)*(d+5.1));
	float stern = smoothstep(22.0, 32.0, q.y) * (1.0 - smoothstep(32.0, 106.0, q.y));
	float trough = cos(q.y * 0.395 + 0.009 * q.x*q.x) * (1.0 - smoothstep(10.0, 26.0, abs(q.x)));
	float jet = (abs(q.x) - 13.6) / 5.4;
	float boil = exp(-jet * jet) * (0.31 + 0.26 * sin(q.y * 0.72 - wave_time * 6.0 + q.x));
	return wake_drive.x * (envelope * crest + stern * (0.38 * trough + boil));
}
