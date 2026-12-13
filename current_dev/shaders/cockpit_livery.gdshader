shader_type canvas_item;
render_mode unshaded;

uniform vec4 enamel : source_color;
uniform vec4 stripe : source_color;
// Width, spacing and count of the recognition bands on each canopy rail.
uniform vec3 bands;

void fragment() {
	vec4 metal = texture(TEXTURE, UV);
	float light = dot(metal.rgb, vec3(0.27, 0.59, 0.14));
	vec2 slope = vec2(dFdx(light), dFdy(light));
	vec2 p = UV * vec2(1376.0, 768.0);
	float side = min(p.x, 1376.0 - p.x);
	bool combiner = side > 490.0 && p.y > 66.0 && p.y < 199.0;
	bool canopy = p.y < 425.0 || (side < 200.0 && p.y < 592.0);
	bool sill = p.y >= 592.0 && side < 240.0;
	if (metal.a > 0.0 && ((canopy && !combiner) || sill)) {
		float along = p.y + side * (sill ? 0.55 : 0.27);
		float band = mod(along, 156.0);
		float marking = (1.0 - smoothstep(bands.x - 1.0, bands.x, mod(band, bands.y))) *
			(1.0 - step(bands.y * bands.z, band));
		vec3 paint = mix(enamel.rgb, stripe.rgb, marking);
		float relief = 0.10 + min(light * 1.65, 1.0);
		float cyan_light = smoothstep(0.06, 0.23, metal.b - metal.r);
		float coverage = sill ? 1.0 - smoothstep(152.0, 240.0, side) : 1.0;
		// Catch the bevels and fasteners already present in each hull's
		// artwork. Worn high points show bare metal through the enamel.
		float worn = smoothstep(0.32, 0.65, light);
		float bevel = clamp(dot(slope, vec2(0.44, 0.89)) * 3.2, 0.0, 0.65);
		float gloss = 1.0 - smoothstep(0.0, 48.0, abs(along - 296.0));
		vec3 coated = metal.rgb * 0.55 + paint * relief * 0.86;
		coated = mix(coated, metal.rgb * vec3(0.84, 0.94, 1.0), worn);
		coated += vec3(0.58, 0.82, 1.0) * (bevel + gloss * 0.17 * relief);
		metal.rgb = mix(metal.rgb, coated, 0.85 * coverage * (1.0 - cyan_light));
	}
	COLOR = metal;
}
