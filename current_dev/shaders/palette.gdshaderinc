// Compress highlights together so coloured lamps keep their hue as they brighten.
// Operate on linear intensities, before conversion to the renderer's output space.
vec3 highlight_rolloff(vec3 linear_color) {
	float peak = max(max(linear_color.r, linear_color.g), linear_color.b);
	float over = max(peak - 0.74, 0.0);
	return linear_color * (1.0 - over * over / (max(peak, 0.74) * (over + 0.26)));
}

vec3 palette_to_output(vec3 color) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	return color;
#else
	// Authored palette values are sRGB; Vulkan lighting operates in linear space.
	return mix(pow((color + vec3(0.055)) / 1.055, vec3(2.4)), color / 12.92, lessThanEqual(color, vec3(0.04045)));
#endif
}
