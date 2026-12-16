// Sample the rest surface. Flesh stretches with its pigmentation as it bends.
float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float tissue(vec3 p) {
	vec3 cell = floor(p);
	vec3 f = fract(p);
	f *= f * (3.0 - 2.0 * f);
	vec4 base = vec4(hash(cell), hash(cell + vec3(0, 1, 0)), hash(cell + vec3(0, 0, 1)), hash(cell + vec3(0, 1, 1)));
	cell.x += 1.0;
	vec4 next = vec4(hash(cell), hash(cell + vec3(0, 1, 0)), hash(cell + vec3(0, 0, 1)), hash(cell + vec3(0, 1, 1)));
	vec4 x = mix(base, next, f.x);
	return mix(mix(x.x, x.y, f.y), mix(x.z, x.w, f.y), f.z);
}

// Surface-gradient bump from rest-space relief in metres.
vec3 skin_normal(vec3 p, vec3 n, float relief) {
	vec3 dx = dFdx(p);
	vec3 dy = dFdy(p);
	vec3 a = cross(dy, n);
	vec3 b = cross(n, dx);
	float det = dot(a, dx);
	vec3 slope = a*dFdx(relief)+b*dFdy(relief);
	return normalize(n - sign(det)*slope / max(abs(det), 0.0000001));
}
