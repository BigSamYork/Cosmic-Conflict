// A stable cube projection avoids the pinched star trails of a latitude map.
// Each source has a fixed angular radius, convolved with the pixel footprint.
vec3 field_noise(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx);
}

vec3 star_map(vec3 ray, float scale, float coverage, float seed) {
	vec3 a = abs(ray);
	vec3 face = a.x >= max(a.y, a.z) ? ray.zyx :
			(a.y >= a.z ? ray.xzy : ray.xyz);
	float depth = abs(face.z);
	vec2 position = (face.xy / depth + vec2(3.0, 5.0)) * scale;
	vec2 cell = floor(position);
	float plane = (a.x == depth ? 1.0 : (a.y == depth ? 2.0 : 3.0)) * sign(face.z);
	vec3 star = field_noise(vec3(cell, plane + seed));
	vec2 offset = fract(position) - (0.19 + star.xy * 0.62);
	float pixel = max(0.0001, length(fwidth(ray))) * scale / depth;
	float magnitude = clamp((star.z - 1.0 + coverage) / max(coverage, 0.001), 0.0, 1.0);
	float power = magnitude * magnitude;
	float r = scale * (0.00024 + 0.00055 * power);
	float width = r * r + 0.26 * pixel * pixel;
	float spread = dot(offset, offset) / width;
	float source = exp(-spread) + 0.033 * power * exp(-0.12 * spread);
	vec3 tint = mix(vec3(0.66, 0.80, 1.00), vec3(1.00, 0.82, 0.63), star.x * star.y);
	return tint * power * source * r * r / width;
}
