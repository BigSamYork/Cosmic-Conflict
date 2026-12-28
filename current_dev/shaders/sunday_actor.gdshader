shader_type spatial;

void fragment() {
	vec3 pigment = COLOR.rgb * COLOR.rgb;
	if (OUTPUT_IS_SRGB) {
		pigment = pow(pigment, vec3(1.0 / 2.2));
	}
	ALBEDO = pigment;
	ROUGHNESS = clamp(UV.x, 0.16, 0.95);
	METALLIC = UV.y * 0.68;
	EMISSION = pigment * COLOR.a * 1.5;
}
