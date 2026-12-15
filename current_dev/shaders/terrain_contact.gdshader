shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;

#include "arrival_curve.gdshaderinc"
uniform float effect_opacity = 1.0;

uniform sampler2D profiles : filter_linear_mipmap, repeat_disable;
uniform bool projection = true;
global uniform vec3 sector_key;
global uniform float graphics_tier;
varying vec4 projection_data;
varying flat vec2 cell;
varying flat float sunlight;

void vertex() {
	projection_data = vec4(0.0);
	cell = vec2(0.0);
	sunlight = 0.0;
	if (projection && graphics_tier > 0.5 && CUSTOM0.w > 0.5 && CUSTOM1.w > 0.01 && length(sector_key.xz) > 0.001) {
		// Project the receiving point back to the vertical plane through
		// the object's origin. Include the actual rise of the terrain.
		vec3 p = VERTEX - CUSTOM0.xyz;
		vec2 key = normalize((transpose(mat3(MODEL_MATRIX)) * sector_key).xz);
		vec2 axis = CUSTOM1.xy;
		float depth = -dot(p.xz, key);
		float height = p.y + depth * sector_key.y / max(0.01, length(sector_key.xz));
		float across = dot(p.xz, vec2(key.y, -key.x));
		float angle = atan(dot(key, vec2(-axis.y, axis.x)), dot(axis, key));
		// Each 64 px tile is one of eight side projections. The back
		// of the same opaque contour reads right to left.
		float bearing = mod(round(angle * (8.0 / PI)), 16.0);
		cell = vec2(mod(bearing, 8.0), CUSTOM0.w - 1.0);
		float x = across / CUSTOM1.z * (bearing < 8.0 ? 0.5 : -0.5);
		projection_data = vec4(x + 0.5, 1.0 - height / CUSTOM1.w, depth,
				depth / min(36.0, CUSTOM1.w * 4.5));
		sunlight = smoothstep(-0.05, 0.15, sector_key.y) * (1.0 - 0.71 * smoothstep(0.28, 0.59, sector_key.y));
	}
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	// Geometry follows the underlying triangles. UV carries distance
	// from the footing in units of each local support radius.
	vec2 a = abs(UV);
	float r = mix(length(a), max(a.x, a.y), UV2.y);
	float near_field = 1.0 - smoothstep(0.07, 0.47, r);
	float far_field = 1.0 - smoothstep(0.20, 1.0, r);
	float range = 1.0 - smoothstep(174.0, 305.0, length(VERTEX));
	float alpha = UV2.x * (0.33 * near_field + 0.67 * far_field) * range;
	vec2 st = projection_data.xy;
	vec2 pixels = max(abs(dFdx(st)), abs(dFdy(st)));
	float edge = max(abs(st.x - 0.5), abs(st.y - 0.5));
	if (sunlight > 0.001 && projection_data.z > 0.02 && projection_data.w < 1.0 && edge < 0.52) {
		float footprint = max(pixels.x, pixels.y) * 64.0;
		float level = clamp(max(1.0 + 1.74 * projection_data.w, log2(max(footprint, 1.0))), 0.0, 3.0);
		// Exclude the neighboring cell at both mip levels.
		float margin = exp2(level) / 64.0;
		vec2 coord = cell + clamp(st, vec2(margin), vec2(1.0 - margin));
		vec2 size = vec2(textureSize(profiles, 0)) / 64.0;
		float mask = textureLod(profiles, coord / size, level).r;
		float contribution = sunlight * (1.0 - smoothstep(0.45, 0.52, edge));
		contribution *= smoothstep(0.02, 0.97, projection_data.z);
		contribution *= 1.0 - smoothstep(0.58, 1.0, projection_data.w);
		alpha += (1.0 - alpha) * range * mask * contribution * 0.49;
	}
	alpha *= effect_opacity * (1.0 - arrival_curvature);
	if (alpha < 0.003) { discard; }
	ALBEDO = OUTPUT_IS_SRGB ? vec3(0.047, 0.051, 0.057) : vec3(0.0012, 0.0014, 0.0019);
	ALPHA = OUTPUT_IS_SRGB ? 1.0 - pow(1.0 - alpha, 1.0 / 2.2) : alpha;
}
