shader_type canvas_item;
render_mode unshaded;

uniform vec4 enamel : source_color;
uniform vec4 stripe : source_color;
uniform vec4 rail_light : source_color = vec4(0.0);
uniform sampler2D trim_tex : repeat_disable, filter_linear;

void fragment() {
	vec4 metal = texture(TEXTURE, UV);
	vec2 frame = vec2(textureSize(TEXTURE, 0));
	vec2 crop = vec2(textureSize(trim_tex, 0));
	vec2 p = UV * frame;
	// The skiff has two different sills. Other stations use a reflected
	// port-side mask. The camera and occluding castings match the artwork.
	float side = min(p.x, frame.x - p.x);
	vec2 q = vec2(crop.x < frame.x ? side : p.x, p.y);
	if (metal.a > 0.90 && q.x < crop.x && q.y < crop.y) {
		vec3 trim = texture(trim_tex, q / crop).rgb;
		float light = dot(metal.rgb, vec3(0.27, 0.59, 0.14));
		float shade = smoothstep(0.038, 0.23, light);
		float cover = trim.r + trim.g;
		// Preserve the textured satin finish, seams and rolled edge highlights.
		vec3 paint = mix(enamel.rgb, stripe.rgb, trim.g / max(cover, 0.001));
		vec3 coating = paint * min(1.12, 1.36 * light + 0.062);
		float specular = smoothstep(0.54, 0.91, light);
		float strength = (0.30 * trim.r + 0.77 * trim.g) * (1.0 - specular * 0.80);
		metal.rgb = mix(metal.rgb, coating, strength * shade);

		// Painted returns pick up a softer reflection than a polished bead.
		// The lamp falls off from the console toward the roof and outer seal.
		vec2 d = (vec2(side, p.y) - vec2(267.0, 575.0)) / vec2(173.0, 186.0);
		float wash = exp2(-dot(d, d));
		float rim = smoothstep(0.0, 0.22, light) * (1.0 - 0.70 * specular);
		metal.rgb += rail_light.rgb * (rail_light.a * trim.b * rim * wash);
	}
	COLOR = metal;
}
