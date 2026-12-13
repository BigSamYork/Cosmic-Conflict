global uniform vec3 sector_ambient;
#ifdef ROCK_FRAGMENT
uniform float effect_opacity = 1.0;
#endif
uniform sampler2D geology : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec4 seam_color : source_color;
uniform bool glacial = false;
uniform float formation = 0.0;
varying vec3 local;

void vertex() {
	local = VERTEX;
}

void fragment() {
	vec3 p = local * (1.15 + 0.13 * formation) + vec3(formation * 0.37, formation * 0.21, 0.0);
	vec3 w = pow(abs(normalize(local)), vec3(4.0));
	w /= max(dot(w, vec3(1)), 0.001);
	vec3 ore = texture(geology,p.yz).rgb*w.x + texture(geology,p.xz).rgb*w.y + texture(geology,p.xy).rgb*w.z;
	vec3 rock = glacial ? vec3(0.24,0.39,0.48) : mix(vec3(0.14,0.097,0.09),vec3(0.26,0.25,0.27),fract(formation * 0.41));
	vec3 minerals = mix(rock, seam_color.rgb, 0.22 + 0.78 * ore.g);
	vec3 paint = minerals * (0.29 + 1.15 * ore.r + 0.5 * ore.b);
	// Convert the packed crater depth to a tangent-space slope on the actual
	// triangle. Scale with the rock, so the same pits also catch light on chips.
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 normal = normalize(cross(dx, dy));
	if (dot(normal, VIEW) < 0.0) { normal = -normal; }
	vec3 tx = cross(dy, normal);
	vec3 ty = cross(normal, dx);
	float area = dot(dx, tx);
	float height = ore.b + 0.12 * ore.g;
	vec3 slope = tx * dFdx(height) + ty * dFdy(height);
	float relief = length(MODEL_MATRIX[0].xyz) * 0.009;
	normal = normalize(normal - sign(area) * slope * relief / max(abs(area), 1e-8));
	vec3 n = normalize(mat3(INV_VIEW_MATRIX) * normal);
	vec3 key = normalize(vec3(-0.47, 0.76, 0.39));
	vec3 eye = mat3(INV_VIEW_MATRIX) * VIEW;
	float cavity = smoothstep(0.17, 0.49, ore.b);
	float rim = pow(1.0 - clamp(dot(n, eye), 0.0, 1.0), 3.0);
	float sparkle = pow(clamp(dot(n, normalize(eye + key)), 0.0, 1.0), glacial ? 55.0 : 26.0);
	vec3 color = paint * (0.27 + 0.82 * max(dot(n, key), 0.0)) * mix(0.65, 1.0, cavity);
	color += seam_color.rgb * ore.g * (0.10 + sparkle * 0.6);
	if (glacial) {
		color += vec3(0.34, 0.77, 1.0) * (0.20 * rim + 0.52 * sparkle) * cavity;
	}
	ALBEDO = paint;
	NORMAL = normal;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	color *= sector_ambient;
	EMISSION = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
#ifdef ROCK_FRAGMENT
	ALPHA = effect_opacity;
#endif
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * max(dot(NORMAL,LIGHT),0.0) / PI;
}
