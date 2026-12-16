shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

#include "hull_plating.gdshaderinc"
global uniform float graphics_tier;
uniform sampler2D deck_pbr_tex : repeat_enable, filter_linear_mipmap_anisotropic;
uniform float reflection_strength : hint_range(0.0, 1.0) = 0.55;
uniform float tile_size = 0.0;
uniform bool is_ship_hull = false;
uniform float hull_detail_scale : hint_range(0.02, 1.5) = 0.19;
uniform float ring_angle = 0.0;
uniform bool berthed = false;
uniform float lamp_power = 1.0;
varying vec3 local_position;
varying vec3 local_normal;
varying vec2 ring_axis;

void vertex() {
	local_position = VERTEX;
	local_normal = NORMAL;
	ring_axis = vec2(1.0, 0.0);
	// The spokes, ribs and windows of the rotating habitat share a pivot.
	// The collar and the cargo spine stay fixed in ship coordinates.
	if (ring_angle != 0.0 && abs(UV.y - 0.375) < 0.002) {
		float c = cos(ring_angle);
		float s = sin(ring_angle);
		ring_axis = vec2(c, s);
		mat2 spin = mat2(vec2(c, s), vec2(-s, c));
		VERTEX.xy = spin * (VERTEX.xy - vec2(0.0, 0.15)) + vec2(0.0, 0.15);
		NORMAL.xy = spin * NORMAL.xy;
	}
}

void fragment() {
	vec3 normal = normalize(NORMAL);
	float finish = UV.x;
	float edge = pow(1.0 - clamp(abs(dot(normal, VIEW)), 0.0, 1.0), 4.0);
	vec3 paint = COLOR.rgb;
	float steel = 1.0 - smoothstep(0.037, 0.067, abs(finish - 0.29));
	float glass = 1.0 - smoothstep(0.013, 0.032, abs(finish - 0.44));
	float frame = 1.0 - smoothstep(0.004, 0.012, abs(finish - 0.18));
	vec3 axes = abs(normalize(local_normal));
	axes = axes * axes * axes * axes;
	axes /= max(0.001, dot(axes, vec3(1.0)));

	if (tile_size > 0.0) {
		// Each texture repeat contains four slabs. Sample the bevel at the
		// actual tile pitch and filter the joints with the screen footprint.
		vec2 tile = local_position.xz / tile_size;
		vec4 wear = texture(deck_pbr_tex, tile * 0.25);
		vec2 distance_to_joint = 0.5 - abs(fract(tile) - 0.5);
		vec2 pixel = clamp(fwidth(tile), vec2(0.00001), vec2(1.0));
		vec2 groove = (1.0 - smoothstep(vec2(0.002), vec2(0.004) + pixel, distance_to_joint))
				* min(vec2(1.0), 0.007 / pixel);
		groove *= 1.0 - smoothstep(vec2(0.12), vec2(0.48), pixel);
		float joint = max(groove.x, groove.y);
		float ramp = tile_size > 1.5 ? 1.0 : 0.0;
		vec3 stone = mix(vec3(0.164, 0.180, 0.183), vec3(0.097, 0.110, 0.119), ramp);
		float weathering = texture(deck_pbr_tex, tile * 0.064 + 0.25).a;
		float height = 0.0018 * wear.r + 0.0011 * wear.b - 0.005 * joint;
		// Normal perturbation in the plane of the floor, independent of camera roll.
		vec2 dx = dFdx(local_position.xz);
		vec2 dy = dFdy(local_position.xz);
		float area = dx.x * dy.y - dx.y * dy.x;
		vec2 slope = (dFdx(height) * dy.yx - dFdy(height) * dx.yx)
				* vec2(1.0, -1.0) * sign(area) / max(abs(area), 0.000001);
		slope = clamp(slope, vec2(-0.18), vec2(0.18)) * axes.y;
		NORMAL = normalize(normal - mat3(VIEW_MATRIX) * vec3(slope.x, 0.0, slope.y));
		// Worn walking lanes catch broad reflections. The rougher apron
		// keeps enough diffuse bounce to read the shadows below landing feet.
		ALBEDO = stone * (0.79 + 0.24 * wear.r + 0.09 * wear.b + 0.32 * weathering) * (1.0 - 0.76 * joint);
		METALLIC = 0.02;
		ROUGHNESS = clamp(0.55 + 0.12 * ramp + 0.20 * weathering - 0.23 * wear.g + 0.23 * joint, 0.35, 0.88);
		SPECULAR = 0.34;
	} else {
		// Paint, bare alloy, dark elastomer and laminated viewports. The
		// environment supplies indirect reflections and the two keys cast light.
		vec3 uv = local_position * (is_ship_hull ? hull_detail_scale : 0.194);
		vec3 brushing = axes.x * texture(deck_pbr_tex, uv.yz).rgb
				+ axes.y * texture(deck_pbr_tex, uv.xz).rgb
				+ axes.z * texture(deck_pbr_tex, uv.xy).rgb;
		paint *= (0.928 + 0.17 * brushing.r) * (1.0 - 0.13 * frame);
		paint = mix(paint, paint * 0.16 + vec3(0.006, 0.013, 0.025), glass);
		float seam = 0.0;
		float satin = 0.0;
		if (is_ship_hull && graphics_tier > 1.5 && panel_material(finish)) {
			vec3 bevel;
			vec3 axis = normalize(local_normal);
			panel_response(local_position, axis, finish, hull_detail_scale, seam, satin, bevel);
			// The material is sampled on the unrotated ring. Rotate the
			// resulting bevel with the spokes before evaluating reflected light.
			vec3 tilted = axis + bevel;
			tilted.xy = mat2(ring_axis, vec2(-ring_axis.y, ring_axis.x)) * tilted.xy;
			NORMAL = normalize(mat3(VIEW_MATRIX) * MODEL_NORMAL_MATRIX * tilted) * (FRONT_FACING ? 1.0 : -1.0);
			paint *= (1.0 - 0.43 * seam) * (1.0 + 0.37 * satin);
		}
		ALBEDO = paint;
		METALLIC = 0.065 + 0.69 * steel + 0.09 * frame;
		float rough = 0.465 - 0.118 * steel + 0.17 * frame + (0.5 - brushing.g) * 0.25;
		ROUGHNESS = mix(clamp(rough + 0.26 * seam - 0.38 * satin, 0.2, 0.93), 0.096, glass);
		SPECULAR = 0.195 + reflection_strength * 0.34 + glass * 0.09;
		EMISSION = (vec3(0.014, 0.023, 0.033) + vec3(0.055, 0.077, 0.093) * edge)
				* reflection_strength * (steel + 1.8 * glass);
		if (finish > 0.8) {
			ALBEDO = paint * 0.085;
			EMISSION = (paint + 0.025) * lamp_power * (1.46 - 0.59 * edge);
			SPECULAR = 0.04;
		} else if (finish > 0.69 && finish < 0.78) {
			if (berthed) { discard; }
			float flow = 1.0 - clamp(UV.y, 0.0, 1.0);
			ALBEDO = paint * 0.04;
			EMISSION = (paint + vec3(0.16, 0.32, 0.45)) * flow * flow * (1.34 - edge);
		}
	}
	// glTF and the generated fittings supply linear vertex colors. The
	// Compatibility renderer expects sRGB material inputs, even for emission.
	if (OUTPUT_IS_SRGB) {
		ALBEDO = pow(max(ALBEDO, vec3(0.0)), vec3(1.0 / 2.2));
		EMISSION = pow(max(EMISSION, vec3(0.0)), vec3(1.0 / 2.2));
	}
}
