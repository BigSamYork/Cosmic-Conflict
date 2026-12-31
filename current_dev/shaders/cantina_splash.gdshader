shader_type spatial;
render_mode depth_draw_never, diffuse_burley, specular_schlick_ggx;

// Overlay only the contacted jacket. Local coordinates carry the stain
// through a torso turn, over the straps, breast pockets and fasteners.
uniform float seconds = 0.0;
uniform bool stew = false;
uniform bool ale = false;
uniform bool voyager = false;
uniform sampler2D flecks : repeat_enable, filter_linear;
varying vec3 coat;

void vertex() {
	// Voyager garments face +Z before their attachment to the walking rig.
	coat = voyager ? VERTEX * vec3(-1., 1., -1.) : VERTEX;
}

float hash(vec2 v) {
	vec3 s = fract(vec3(v.xyx) * vec3(0.1031, 0.11369, 0.13787));
	s += dot(s, s.yzx + 19.19);
	return fract((s.x + s.y) * s.z);
}

void fragment() {
	if (coat.z > -0.051 || seconds < 0.10 || seconds > 1.67) {
		discard;
	}
	float bloom = smoothstep(0.11, 0.29, seconds);
	float drip = smoothstep(0.23, 1.4, seconds);
	vec2 p = coat.xy - vec2(-0.015, 0.361);
	vec3 grain = texture(flecks, p * 4.8).gbr;
	float rough = texture(flecks, p * 1.59).r;
	p += 0.012 * (grain.rg - vec2(0.5));
	float column = floor((p.x + 0.02) * 36.0);
	float seed = hash(vec2(column, 0.34));
	float reach = drip * seed * 0.173;
	float rivulet = smoothstep(0.25, 0.48, fract((p.x + 0.02) * 36.0)) *
		(1.0 - smoothstep(0.5, 0.79, fract((p.x + 0.02) * 36.0)));
	// Stretch the wet edge out into fingers radiating from the impact.
	vec2 warp = vec2(p.x * 0.87, p.y + 0.033 * drip);
	float radius = length(warp);
	vec2 radial = warp / max(0.015, radius);
	float lobe = texture(flecks, radial * 0.49).g;
	float edge = (0.085 + 0.12 * max(0.0, lobe - 0.31) +
		0.073 * (rough - 0.34) + 0.032 * (grain.r - 0.4)) * bloom;
	float wet = edge - radius;
	float run = min(0.07 - abs(p.x), min(0.0 - p.y, p.y + 0.091 + reach));
	wet = max(wet, min(run, (rivulet - 0.31) * reach));
	// Wisps of foam and individual spatters at the edge of the splash.
	vec2 grid = p * 31.0;
	vec2 cell = floor(grid);
	float size = hash(cell);
	vec2 dot_at = vec2(hash(cell + 3.9), hash(cell + 8.4)) * 0.58 + 0.21;
	float speck = (0.20 * size - length(fract(grid) - dot_at)) * 0.031;
	wet = max(wet, min(speck, (edge * 1.85 - radius) * size));
	float alpha = smoothstep(-0.001, 0.002, wet) * bloom * (1.0 - smoothstep(1.26, 1.66, seconds));
	if (alpha < 0.018) {
		discard;
	}
	float rim = 1.0 - smoothstep(0.0, 0.011, wet);
	vec3 broth = mix(vec3(0.62, 0.096, 0.009), vec3(1.0, 0.36, 0.035), grain.g + 0.34 * rim);
	vec3 beer = mix(vec3(0.45, 0.18, 0.018), vec3(1.0, 0.85, 0.54),
		smoothstep(0.38, 0.66, grain.b + 0.44 * rim + p.y * 3.2));
	float beer_mix = ale ? (stew ? smoothstep(-0.05, 0.075, p.x + 0.07 * (grain.g - 0.5)) : 1.0) : 0.0;
	vec3 liquid = mix(broth, beer, beer_mix);
	ALBEDO = OUTPUT_IS_SRGB ? pow(liquid, vec3(1.0 / 2.2)) : liquid;
	EMISSION = liquid * 0.17;
	ROUGHNESS = 0.12 + 0.14 * rough;
	SPECULAR = 0.76;
	ALPHA = alpha * 0.92;
}
