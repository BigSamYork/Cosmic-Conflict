shader_type canvas_item;
render_mode unshaded;

// A broad wash behind the display stand rolls into a darker floor. Sample
// only the coverage of the actual hull for the diffuse shadow on the sweep.
void fragment() {
	vec2 p = UV - vec2(0.49, 0.40);
	float wash = exp(-dot(p, p * vec2(5.3, 2.8)));
	float floor_light = smoothstep(0.48, 0.88, UV.y);
	vec3 backing = mix(vec3(0.045, 0.079, 0.105), vec3(0.22, 0.295, 0.345), wash);
	backing += floor_light * vec3(0.044, 0.054, 0.060);
	vec2 floor_uv = vec2(UV.x - 0.035, (UV.y - 0.77) * 1.85 + 0.47);
	float shadow = 0.0;
	for (int y = -1; y <= 1; ++y) {
		for (int x = -1; x <= 1; ++x) {
			shadow += texture(TEXTURE, floor_uv + vec2(float(x) * 0.041, float(y) * 0.14)).a;
		}
	}
	backing *= 1.0 - 0.42 * shadow / 9.0;
	vec4 hull = texture(TEXTURE, UV);
	// The transparent 3D viewport already resolves its edges against black.
	COLOR = vec4(backing * (1.0 - hull.a) + hull.rgb, 1.0);
}
