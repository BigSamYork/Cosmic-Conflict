shader_type spatial;
global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
global uniform float graphics_tier;
render_mode cull_disabled, ambient_light_disabled, shadows_disabled;

#include "ground_finish.gdshaderinc"
#include "pursuit_shadow.gdshaderinc"

void vertex() {
	position_on_course = VERTEX;
	course_normal = NORMAL;
}

void fragment() {
	vec3 eye = normalize(transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX) * VIEW);
	// The canyon and glacier wind their triangles in opposite directions.
	NORMAL = faceforward(normalize(NORMAL), -VIEW, NORMAL);
	ground_finish(eye, COLOR.rgb, ALBEDO, EMISSION, ROUGHNESS, SPECULAR);
	float contact = pursuit_contact(position_on_course.xz);
	ALBEDO *= contact;
	EMISSION *= contact;
	SPECULAR *= contact;
}
