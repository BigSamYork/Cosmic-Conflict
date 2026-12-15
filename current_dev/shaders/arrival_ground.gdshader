shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, shadows_disabled;
global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
global uniform float graphics_tier;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "ground_finish.gdshaderinc"

uniform vec4 base_color : source_color = vec4(1.0);
uniform bool use_vertex_color = false;
uniform bool use_swatch = false;
uniform float effect_opacity = 0.0;

void vertex() {
	position_on_course = VERTEX;
	course_normal = NORMAL;
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	// Resolve the depth of all opaque surfaces under the dense part of the
	// cloud. Stippling the terrain itself turns the whole valley into noise.
	if (effect_opacity <= 0.0) { discard; }
	float alpha = base_color.a * (use_vertex_color ? COLOR.a : 1.0);
	if (alpha < 1.0 && alpha <= arrival_coverage_sample(FRAGCOORD.xy)) { discard; }
	NORMAL = faceforward(normalize(NORMAL), -VIEW, NORMAL);
	if (use_swatch) {
		vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * VIEW);
		ground_finish(eye, COLOR.rgb, ALBEDO, EMISSION, ROUGHNESS, SPECULAR);
	} else {
		ALBEDO = vec3(0.0);
		SPECULAR = 0.0;
		ROUGHNESS = 1.0;
		EMISSION = base_color.rgb * (use_vertex_color ? palette_to_output(COLOR.rgb) : vec3(1.0)) * sector_ambient;
	}
	float mist = arrival_mist(length(VERTEX), effect_opacity);
	ALBEDO *= 1.0 - mist;
	SPECULAR *= 1.0 - mist;
	EMISSION = mix(EMISSION, arrival_scatter(sector_ambient), mist);
}
