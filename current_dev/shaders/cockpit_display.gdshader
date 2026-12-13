shader_type canvas_item;
render_mode unshaded;

uniform vec3 inverse_row_0;
uniform vec3 inverse_row_1;
uniform vec3 inverse_row_2;
uniform vec4 atlas_rect;
varying vec2 panel_position;

void vertex() {
	panel_position = VERTEX;
}

void fragment() {
	vec3 point = vec3(panel_position, 1.0);
	vec2 panel_uv = vec2(dot(inverse_row_0, point), dot(inverse_row_1, point)) / dot(inverse_row_2, point);
	vec2 uv = atlas_rect.xy + TEXTURE_PIXEL_SIZE * 0.5 +
		clamp(panel_uv, vec2(0.0), vec2(1.0)) * (atlas_rect.zw - TEXTURE_PIXEL_SIZE);
	vec4 signal_color = texture(TEXTURE, uv);
	// Reflections live on the inclined panel, behind its luminous glyphs.
	// Use distance in screen pixels so the polished lip survives scaling.
	vec2 edge = min(panel_uv, 1.0 - panel_uv) / max(fwidth(panel_uv), vec2(0.0001));
	float rim = 1.0 - smoothstep(0.35, 1.6, min(edge.x, edge.y));
	float spot = panel_uv.x + 0.52 * panel_uv.y;
	float broad = 1.0 - smoothstep(0.0, 0.53, spot);
	float narrow = 1.0 - smoothstep(0.0, 0.045, abs(spot - 0.29));
	float film = 0.17 * rim + 0.068 * broad + 0.033 * narrow;
	float reflection = film * (1.0 - signal_color.a);
	float opacity = signal_color.a + reflection;
	vec3 layer = signal_color.rgb * signal_color.a + vec3(0.52, 0.83, 0.93) * reflection;
	COLOR = vec4(layer / max(opacity, 0.0001), opacity);
}
