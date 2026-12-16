shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, depth_draw_never, cull_back;
#include "plume.gdshaderinc"
#include "palette.gdshaderinc"

global uniform vec3 sector_key;
varying vec2 plate;
varying flat float seed;

// The canonical cap maps its two in-plane axes to the original hull edges.
// Recover barycentric coordinates on both surfaces of the folded plate.
void vertex() {
	bool back = VERTEX.z < -0.5;
	plate = VERTEX.xy / (back ? 0.84 : 1.0) + vec2(1.0 / 3.0);
	NORMAL = vec3(0.0, 0.0, back ? -1.0 : 1.0);
	seed = fract(float(INSTANCE_ID) * 0.754878 + (back ? 0.631 : 0.231));
}

void fragment() {
	vec3 n = normalize(mat3(INV_VIEW_MATRIX) * NORMAL);
	vec3 view = mat3(INV_VIEW_MATRIX) * VIEW;
	vec3 key = normalize(sector_key + vec3(0.00001));
	float edge = min(min(plate.x, plate.y), 1.0 - plate.x - plate.y);
	float coarse = plume_noise(plate * 9.0 + seed * 17.3);
	float grit = plume_noise(plate * vec2(77.0, 34.0) + 1.73 * coarse);
	float heat = 1.0 - smoothstep(0.001, 0.023 + 0.074 * coarse, edge);
	float soot = mix(0.27, 0.67, grit) * heat;
	vec3 paint = COLOR.rgb * (0.85 + 0.22 * coarse + 0.06 * grit) * (1.0 - soot);
	// Highly polished exposed flecks flash only as a fragment turns into
	// the key light. The remaining paint stays readable in a dark sector.
	float facing = clamp(dot(n, view), 0.0, 1.0);
	float daylight = max(dot(n, key), 0.0);
	float glint = pow(max(dot(reflect(-view, n), key), 0.0), 54.0);
	vec3 bounce = mix(vec3(0.17,0.14,0.13), vec3(0.31,0.40,0.49), 0.5 + 0.5 * n.y);
	vec3 reflection = vec3(0.16,0.23,0.34) * (0.05 + 0.43 * pow(1.0 - facing, 3.0));
	vec3 light = paint * (bounce + vec3(0.91,0.83,0.74) * daylight) + reflection;
	light += vec3(0.84,0.74,0.61) * glint * (0.16 + heat * grit);
	light = highlight_rolloff(light);
	EMISSION = OUTPUT_IS_SRGB ? pow(light, vec3(1.0 / 2.2)) : light;
	ALBEDO = paint * 0.42;
	ROUGHNESS = mix(0.62, 0.39, grit);
	ALPHA = COLOR.a;
}
