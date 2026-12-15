shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;

uniform vec3 inverse_row_0;
uniform vec3 inverse_row_1;
uniform vec3 inverse_row_2;
uniform vec4 atlas_rect;
uniform vec4 window_light;
varying vec2 panel_position;

void vertex() {
	panel_position = VERTEX;
}

void fragment() {
	vec3 point = vec3(panel_position, 1.0);
	vec2 p = vec2(dot(inverse_row_0, point), dot(inverse_row_1, point)) / dot(inverse_row_2, point);
	vec2 uv = atlas_rect.xy + p * atlas_rect.zw;
	// A projected pixel may span multiple atlas texels at 720p. Bound each
	// sample to the current instrument, including the filter footprint.
	vec2 lo = atlas_rect.xy + TEXTURE_PIXEL_SIZE * 0.5;
	vec2 hi = atlas_rect.xy + atlas_rect.zw - TEXTURE_PIXEL_SIZE * 0.5;
	vec2 u = dFdx(uv) * 0.21;
	vec2 v = dFdy(uv) * 0.21;
	vec4 ink = (texture(TEXTURE, clamp(uv + u + v, lo, hi))
		+ texture(TEXTURE, clamp(uv - u + v, lo, hi))
		+ texture(TEXTURE, clamp(uv + u - v, lo, hi))
		+ texture(TEXTURE, clamp(uv - u - v, lo, hi))) * 0.25;
	// The transparent SubViewport already stores premultiplied glyphs.
	// Modestly reinforce their fractional coverage at smaller sizes.
	ink *= 1.0 + 0.32 * (1.0 - smoothstep(0.12, 0.80, ink.a));

	vec2 edge = min(p, 1.0 - p) / max(fwidth(p), vec2(0.0001));
	float rim = min(min(edge.x, edge.y), edge.x + edge.y - 1.4);
	float shade = 0.15 + 0.42 * (1.0 - smoothstep(0.0, 5.4, rim));
	shade += 0.13 * (1.0 - smoothstep(0.0, 17.0, edge.x + edge.y));
	// Window and narrow mullion reflections approach from different angles
	// across the six tilted panes. Both fade beneath the gasket and letters.
	float panel = dot(p - 0.5, window_light.xy) - window_light.z;
	float reflection = 1.0 - smoothstep(0.0, 0.31, abs(panel));
	reflection *= 0.48 + 0.52 * smoothstep(0.013, 0.042, abs(panel + 0.073));
	float film = reflection * window_light.w * smoothstep(0.5, 5.5, rim);
	film += 0.067 * (1.0 - smoothstep(0.0, 0.95, abs(rim - 1.4))) * (1.0 - p.y);
	vec4 glass = vec4(vec3(0.008, 0.019, 0.029) * shade + vec3(0.45, 0.68, 0.82) * film, shade + film);
	COLOR = (ink + (1.0 - ink.a) * glass) * smoothstep(-0.3, 0.55, rim);
}
