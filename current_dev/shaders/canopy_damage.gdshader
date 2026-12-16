shader_type canvas_item;
render_mode unshaded;

uniform sampler2D detail_tex : repeat_disable, filter_linear_mipmap;
uniform sampler2D frame_tex : source_color, repeat_disable, filter_linear;
uniform float damage : hint_range(0.0, 1.0) = 0.0;
uniform float hit_flash : hint_range(0.0, 1.0) = 0.0;
uniform vec4 frame_sites = vec4(146.0, 286.0, 1245.0, 346.0);
uniform vec2 seal_origin = vec2(157.0, 602.0);

const vec2 ART = vec2(1376.0, 768.0);

// A through-crack stops at the first mullion. Only test pixels carrying
// a visible fracture. The shutters and wide arch of the active frame
// are included, so a mark cannot reappear on the next pane over.
bool crosses_frame(vec2 start, vec2 span) {
	for (int i = 1; i < 12; i++) {
		vec2 pos = start + span * (float(i) / 12.0);
		if (textureLod(frame_tex, pos / ART, 0.0).a > 0.62) {
			return true;
		}
	}
	return false;
}

vec4 fracture(vec2 p, vec2 site, vec2 cell, vec2 radius, vec3 stages, float footprint) {
	if (damage < stages.x) { return vec4(0.0); }
	vec2 dist = p - site;
	vec2 local = dist / radius;
	float d = length(local);
	// Hairline chips at low damage spread from the same site as the
	// later impact. Growth reveals more detail without moving old cracks.
	float spread = smoothstep(stages.y, stages.z, damage);
	float reach = 0.046 + 0.938 * sqrt(spread);
	if (d > reach) { return vec4(0.0); }
	vec2 uv = (cell + 0.5 + local * 0.5) * 0.5;
	float lod = max(0.0, log2(footprint * 256.0 / min(radius.x, radius.y)));
	vec4 map = textureLod(detail_tex, uv, lod);
	float growth = 1.0 - smoothstep(reach * 0.75, reach, d);
	float strength = growth * smoothstep(stages.x, stages.x + 0.058, damage);
	vec4 mask = strength * map;
	if (dot(mask, vec4(1.0)) <= 0.008 || crosses_frame(site, dist)) {
		return vec4(0.0);
	}
	return mask;
}

// The compressed edge and peeled metal lip face opposite directions.
// Use actual panel paint beneath both and keep the livery in the dent.
vec4 gouge(vec2 p, vec2 site, vec2 radii, vec2 across, float onset, vec3 paint) {
	vec2 delta = p - site;
	vec2 uv = vec2(dot(delta, across), dot(delta, vec2(-across.y, across.x))) / radii;
	float strength = smoothstep(onset, onset + 0.14, damage);
	float r = length(uv);
	if (r > 1.7 || strength <= 0.0) { return vec4(0.0); }
	float edge = r + 0.117 * sin(uv.x * 7.6 + site.y) + 0.038 * cos(uv.y * 18.0);
	float cavity = 1.0 - smoothstep(0.26, 0.96, edge);
	float wall = smoothstep(0.18, 0.82, edge) * (1.0 - smoothstep(0.82, 1.13, edge));
	float lip = 1.0 - smoothstep(0.012, 0.34, abs(edge - 1.05));
	float face = clamp(dot(uv, vec2(0.4, 0.79)), -1.0, 1.0);
	float chip = smoothstep(0.08, 0.8, sin(uv.x * 12.0 + uv.y * 7.0));
	vec3 tint = paint * (0.39 + 0.24 * face + 0.41 * lip);
	tint += vec3(0.46, 0.49, 0.48) * (wall * max(0.0, face) * 0.51 +
		lip * max(0.0, -face) * (0.23 + 0.77 * chip));
	return vec4(max(tint, vec3(0.0)), strength * min(0.79, cavity + wall * 0.82 + 0.76 * lip));
}

void fragment() {
	vec2 p = UV * ART;
	float footprint = max(0.25, max(fwidth(p.x), fwidth(p.y)));
	if (damage <= 0.005 || p.y > 604.0 || (p.x > 488.0 && p.x < 888.0)) { discard; }
	vec4 frame = texture(frame_tex, UV);
	vec4 result = vec4(0.0);
	if (frame.a < 0.08) {
		vec4 splinters = fracture(p, vec2(238.0, 346.0), vec2(0.0), vec2(216.0, 184.0),
			vec3(0.03, 0.22, 0.56), footprint);
		splinters = max(splinters, fracture(p, vec2(1132.0, 274.0), vec2(1.0, 0.0),
			vec2(253.0, 176.0), vec3(0.13, 0.35, 0.72), footprint));
		splinters = max(splinters, fracture(p, vec2(312.0, 98.0), vec2(0.0, 1.0),
			vec2(129.0, 182.0), vec3(0.28, 0.52, 0.88), footprint));
		splinters = max(splinters, fracture(p, vec2(1064.0, 454.0), vec2(1.0),
			vec2(164.0, 123.0), vec3(0.48, 0.66, 0.96), footprint));
		// Dark secondary image behind the outer split, with granular
		// transmission loss at the impact and thin, discontinuous facets.
		float shadow = splinters.g * 0.71;
		float frost = splinters.b * 0.64;
		float glint = splinters.r * 0.92 + splinters.a * 0.47;
		float opacity = max(0.0001, shadow + glint + frost);
		vec3 flash = vec3(0.23, 0.084, 0.031) * hit_flash;
		vec3 color = vec3(0.024, 0.043, 0.054) * shadow + vec3(0.61, 0.69, 0.72) * frost;
		color += (vec3(0.82, 0.91, 0.96) + flash) * glint;
		result = vec4(color / opacity, min(opacity, 0.91));
	} else if (frame.a > 0.985) {
		result = gouge(p, seal_origin - vec2(25.0, 28.0), vec2(14.0, 4.6),
			vec2(0.91, 0.41), 0.14, frame.rgb);
		result += gouge(p, vec2(1204.0, seal_origin.y - 11.0), vec2(8.8, 3.1),
			vec2(0.94, -0.34), 0.36, frame.rgb);
		result += gouge(p, frame_sites.xy, vec2(12.6, 4.4), vec2(0.34, -0.94), 0.52, frame.rgb);
		result += gouge(p, frame_sites.zw, vec2(9.7, 4.2), vec2(0.57, 0.82), 0.68, frame.rgb);
	}
	if (result.a < 0.005) { discard; }
	COLOR = result;
}
