#include "palette.gdshaderinc"

// Additive energy is blended into linear buffers on Mobile and sRGB buffers
// on Compatibility. Approximate a dark background for the latter to keep
// low-energy scatter from vanishing while preserving the hue of hot edges.
vec3 radiance(vec3 energy) {
	vec3 light = highlight_rolloff(max(energy, vec3(0.0)));
	return OUTPUT_IS_SRGB ? 1.15 * (sqrt(light + vec3(0.018)) - vec3(0.134164)) : light;
}
