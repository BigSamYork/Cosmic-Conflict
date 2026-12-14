shader_type canvas_item;
render_mode unshaded;

uniform vec4 enamel : source_color;
uniform vec4 stripe : source_color;
// Width, spacing and count of the recognition bands on each canopy rail.
uniform vec3 bands;
uniform sampler2D grime_tex : repeat_enable, filter_linear_mipmap;

void fragment() {
	vec4 metal = texture(TEXTURE, UV);
	float light = dot(metal.rgb, vec3(0.27, 0.59, 0.14));
	vec2 slope = vec2(dFdx(light), dFdy(light));
	vec2 p = UV * vec2(1376.0, 768.0);
	float side = min(p.x, 1376.0 - p.x);
	bool combiner = side > 486.0 && p.y > 60.0 && p.y < 196.0;
	// Smoothly cover upper canopy arches and outer metallic canopy sills without hard cutoffs,
	// leaving glass edge glints (alpha < 0.92), rubber seals, and dark elastomer coaming untouched.
	float canopy_zone = (1.0 - smoothstep(520.0, 566.0, p.y)) * (combiner ? 0.0 : 1.0);
	float sill_zone = smoothstep(535.0, 575.0, p.y) * (1.0 - smoothstep(195.0, 242.0, side));
	float coverage = clamp(max(canopy_zone, sill_zone), 0.0, 1.0);
	float alloy_mask = smoothstep(0.16, 0.25, light);
	if (metal.a > 0.92 && coverage > 0.005 && alloy_mask > 0.01) {
		float along = p.y + side * (sill_zone > canopy_zone ? 0.52 : 0.27);
		float band = mod(along, 168.0);
		float marking = (1.0 - smoothstep(bands.x - 1.2, bands.x + 0.5, mod(band, bands.y))) *
			(1.0 - step(bands.y * bands.z, band));
		vec3 paint = mix(enamel.rgb, stripe.rgb, marking);
		float cyan_light = smoothstep(0.06, 0.23, metal.b - metal.r);
		// Preserve 3D cylindrical tube shading, brushed grain, seams, and specular highlights,
		// and weather the livery enamel with GIMP-authored soot, grease streaks, and chipped paint.
		vec4 grime = texture(grime_tex, p / 280.0);
		float soot = smoothstep(0.28, 0.76, grime.r);
		float oil = smoothstep(0.45, 0.82, grime.g);
		float chipped = smoothstep(0.56, 0.84, grime.b);
		float micro_relief = clamp(light * 1.55, 0.05, 1.18);
		float spec_keep = smoothstep(0.50, 0.82, light);
		float bevel = clamp(dot(slope, vec2(0.44, 0.89)) * 2.1, 0.0, 0.34);
		vec3 weathered_paint = paint * (1.0 - 0.42 * soot - 0.32 * oil);
		vec3 anodized = mix(metal.rgb * (0.32 + 0.95 * weathered_paint), weathered_paint * micro_relief, 0.34);
		anodized = mix(anodized, metal.rgb * vec3(0.88, 0.92, 0.97), max(spec_keep * 0.78, chipped * 0.68));
		anodized += vec3(0.52, 0.76, 0.94) * bevel * 0.34 * (1.0 - 0.5 * soot);
		float blend = (sill_zone > canopy_zone ? 0.56 : 0.70) * coverage * alloy_mask * (1.0 - cyan_light);
		metal.rgb = mix(metal.rgb, clamp(anodized, vec3(0.0), vec3(1.0)), blend);
	}
	COLOR = metal;
}
