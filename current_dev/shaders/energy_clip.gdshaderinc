// Clip a centre segment in view space before expanding a luminous ribbon.
// Expanding through the eye first can invert a triangle across the viewport.
vec2 visible_interval(vec3 start, vec3 end, float cut) {
	float depth = end.z - start.z;
	float t = clamp((cut - start.z) / (abs(depth) < 0.00001 ? 0.00001 : depth), 0.0, 1.0);
	return vec2(start.z > cut ? t : 0.0, end.z > cut ? t : 1.0);
}
