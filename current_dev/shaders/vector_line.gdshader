shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"

uniform float halo_strength : hint_range(0.0, 1.0) = 0.65;
uniform float stroke_width = 1.4;
uniform float fade_start = 850.0;
uniform float fade_end = 1150.0;
uniform float effect_opacity : hint_range(0.0, 1.0) = 1.0;
uniform float emission_gain = 1.0;
varying float view_depth;
varying vec2 side_and_w;

void vertex() {
	vec4 view = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	vec4 other = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX + NORMAL, 1.0));
	if (arrival_curvature > 0.0) {
		view = VIEW_MATRIX * vec4(arrival_world_position((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz), 1.0);
		other = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(arrival_world_position((MODEL_MATRIX * vec4(VERTEX + NORMAL, 1.0)).xyz), 1.0));
	}
	vec4 clip = PROJECTION_MATRIX * view;
	// Take the difference in homogeneous coordinates. A segment crossing the
	// eye plane keeps a consistent winding and never divides by a zero depth.
	vec2 delta = (other.xy * clip.w - clip.xy * other.w) * VIEWPORT_SIZE;
	vec2 direction = dot(delta, delta) < 1e-10 ? vec2(1.0, 0.0) : normalize(delta);
	vec2 sideways = vec2(-direction.y, direction.x);
	float extent = stroke_width + halo_strength * 4.5;
	clip.xy += sideways * UV.y * extent * 2.0 / VIEWPORT_SIZE * clip.w;
	side_and_w = vec2(UV.y, 1.0) * clip.w;
	// A view-space bias works with either depth convention without clipping distant strokes.
	vec4 biased = PROJECTION_MATRIX * (view + vec4(0.0, 0.0, min(0.025, abs(view.z) * 0.01), 0.0));
	if (abs(biased.w) > 0.0001) {
		clip.z = biased.z * clip.w / biased.w;
	}
	POSITION = clip;
	view_depth = -view.z;
	COLOR.rgb = palette_to_output(COLOR.rgb);
}

void fragment() {
	// Undo perspective correction only across the width, keeping a subpixel
	// filament stable where one end of a trail is much nearer than the other.
	float x = abs(side_and_w.x / max(side_and_w.y, 0.00001));
	float distance_to_line = x * (stroke_width + halo_strength * 4.5);
	float radius = stroke_width * 0.46;
	float core = 1.0 - smoothstep(radius - 0.55, radius + 0.55, distance_to_line);
	float halo = exp(-distance_to_line * 0.72) * 0.32 * halo_strength * (1.0 - smoothstep(0.7, 1.0, x));
	ALBEDO = COLOR.rgb * emission_gain;
	ALPHA = clamp(core + halo, 0.0, 1.0) * (1.0 - smoothstep(fade_start, fade_end, view_depth)) * COLOR.a * effect_opacity;
}
