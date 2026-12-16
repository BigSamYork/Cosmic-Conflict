// A single pursuit can be active. Project in course coordinates so the
// contact follows both sloped triangles and the displaced ocean surface.
// xy = hull centre, zw = the long axis projected onto the flight corridor.
global uniform vec4 pursuit_shadow;
// Inverse support radii, centre opacity and penumbra width.
global uniform vec4 pursuit_shape;

float pursuit_contact(vec2 xz) {
	if (pursuit_shape.z <= 0.0) { return 1.0; }
	vec2 delta = xz - pursuit_shadow.xy;
	vec2 axis = pursuit_shadow.zw;
	vec2 q = abs(vec2(dot(delta, vec2(axis.y, -axis.x)), dot(delta, axis))) * pursuit_shape.xy;
	if (max(q.x, q.y) >= 1.0) { return 1.0; }
	// Rounded chassis corners and denser contact along the two rows of
	// running gear. Separation from the ground spreads the penumbra.
	float width = pursuit_shape.w;
	float radius = mix(length(q), max(q.x, q.y), 0.52);
	float shade = 1.0 - smoothstep(0.12, 1.0, radius);
	float rail = 1.0 - smoothstep(0.0, 0.22 + width * 0.21, abs(q.x - 0.54));
	rail *= 1.0 - smoothstep(0.39, 0.85, q.y);
	float contact = 1.0 - pursuit_shape.z * (shade + rail * (1.0 - shade) * (0.56 - width * 0.45));
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	contact = pow(contact, 1.0 / 2.2);
#endif
	return contact;
}
