shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;

global uniform vec3 sector_ambient;
uniform vec4 tint : source_color;
// Physical width, fall speed, crosswind and base aspect.
uniform vec4 conditions;
uniform float flight_time = 0.0;
uniform int kind;
const int ASH = 0;
const int SNOW = 1;
const int RAIN = 2;
const int POLLEN = 3;
const int SQUALL = 4;
const int SAND = 5;

varying vec3 pigment;
varying vec3 profile; // Opacity, silhouette variation, droplet fraction.

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	float t = flight_time;
	float spin = TAU * seed.x + t * (1.7 + seed.z * 3.8);
	float gust = sin(t * 0.94 + 1.3 * sin(t * 0.27));
	float size = conditions.x * (0.41 + 1.02 * seed.w * seed.w);
	float aspect = conditions.w;
	float fall = conditions.y * (0.77 + 0.48 * seed.w);
	float wind = conditions.z;
	float opacity = 0.46 + 0.37 * seed.y;
	vec3 light = tint.rgb;
	vec2 offset = vec2(0.0);
	vec3 parcel = seed.xyz;
	bool spray = kind == SQUALL && seed.w < 0.42;
	bool rain = kind == RAIN || (kind == SQUALL && !spray);
	float forward = 31.0 + 5.0 * seed.x;
	if (kind == ASH) {
		// Some motes retain a glowing edge for just part of their ascent.
		float spark = smoothstep(0.57, 0.94, seed.z) * pow(max(0.0, sin(spin * 1.28)), 3.0);
		light = mix(tint.rgb * (0.16 + 0.51 * seed.w), vec3(2.9, 0.65, 0.075), spark);
		size *= 0.78 + 0.42 * abs(cos(spin));
		aspect += 0.59 * seed.y;
		offset = vec2(0.74 * sin(spin * 0.35), 0.42 * cos(spin * 0.53));
		opacity *= 0.84 + 0.16 * spark;
	} else if (kind == SNOW) {
		float face = 0.47 + 0.53 * abs(cos(spin));
		size *= face;
		aspect += 0.66 * (1.0 - face) + 0.15 * seed.z;
		offset = vec2(1.39 * gust + 0.45 * sin(spin * 0.84), 0.12 * sin(spin));
		light *= 0.48 + 0.58 * face + 0.33 * seed.y;
		opacity *= 0.53 + 0.47 * face;
	} else if (rain) {
		float backlight = smoothstep(0.68, 1.0, sin(2.3 * spin + seed.w * 7.1));
		if (kind == RAIN) {
			vec3 window = mix(vec3(0.72, 0.51, 0.39), vec3(0.32, 0.70, 1.0), seed.y);
			light = mix(light, window, backlight * 0.71);
		}
		aspect *= 0.73 + 0.84 * seed.x;
		opacity *= 0.54 + 0.27 * backlight;
		offset.x = (kind == SQUALL ? 1.14 : 0.65) * gust;
	} else if (spray) {
		// The spray curls out of the wave troughs underneath the longer rain.
		wind *= 1.65;
		fall = 0.69 + 1.25 * seed.x;
		size *= 1.54;
		aspect = 1.5 + 1.5 * seed.z;
		light = vec3(0.74, 0.90, 0.95);
		offset.y = 1.27 * sin(spin * 0.83);
	} else if (kind == POLLEN) {
		float eddy = t * 0.7 + TAU * seed.z;
		offset = vec2(1.2 * sin(eddy + 0.76 * gust), 0.52 * cos(eddy * 1.4));
		light *= 0.88 + 0.46 * seed.x;
		opacity *= 0.70 + 0.20 * cos(spin * 0.42);
		forward *= 0.78;
	} else {
		// Four grains travel together in each short sand streamer.
		float group = floor(float(INSTANCE_ID) * 0.25) + 1.0;
		parcel = fract(sin(group * vec3(9.18, 34.11, 71.61)) * vec3(1931.1, 791.1, 1171.4));
		float trail = seed.x - 0.5;
		offset = vec2(trail * 4.6 + gust * 1.5, -trail * 0.89 + seed.y * 0.48);
		fall = conditions.y * (0.56 + parcel.x * 0.76);
		forward = 30.0 + parcel.y * 4.0;
		light *= 0.47 + 0.52 * seed.z;
		opacity *= 0.76;
		aspect *= 0.74 + 0.83 * seed.y;
	}
	// Work in a level coordinate frame. When the pilot banks, gravity
	// and the crosswind stay fixed to the horizon outside the glass.
	vec2 up = vec2(INV_VIEW_MATRIX[0].y, INV_VIEW_MATRIX[1].y);
	up = dot(up, up) > 0.0001 ? normalize(up) : vec2(0.0, 1.0);
	mat2 level = mat2(vec2(up.y, -up.x), up);
	vec2 spread = vec2(94.0, 63.0);
	vec2 flow = vec2(wind, -fall);
	vec2 position = (fract(parcel.xy + t * flow / spread) - 0.5) * spread + offset;
	float edges = 1.0 - smoothstep(0.43, 0.50, max(abs(position.x / spread.x), abs(position.y / spread.y)));
	float depth = fract(parcel.z - t * forward / 64.0);
	float distance_m = 3.4 + depth * 64.0;
	if (spray) {
		position.y = position.y * 0.29 - 6.2;
		opacity *= 1.0 - smoothstep(-0.12, 0.09, position.y / distance_m);
	}
	vec2 motion = flow + (position / distance_m) * forward;
	vec2 axis = vec2(sin(spin), cos(spin));
	if (rain || spray || kind == SAND) {
		// The long exposure follows the shower. A smaller component of
		// apparent motion fans out around the forward vanishing point.
		float parallax = kind == RAIN ? 0.17 : (kind == SQUALL ? 0.24 : 0.09);
		vec2 velocity = mix(flow, motion, parallax);
		axis = velocity / max(length(velocity), 0.01);
		aspect *= clamp(length(velocity) / max(length(flow), 1.0), 0.67, 1.62);
	}
	float pixel = 2.0 * distance_m / (VIEWPORT_SIZE.y * abs(PROJECTION_MATRIX[1][1]));
	float width = max(1.65 * pixel, size);
	float height = max(1.81 * pixel, size * aspect);
	vec2 shape = VERTEX.y * axis * height + VERTEX.x * vec2(axis.y, -axis.x) * width;
	VERTEX = vec3(level * (position + shape), -distance_m);
	float focus = smoothstep(0.0, 0.10, depth) * (1.0 - smoothstep(0.78, 1.0, depth));
	float sight = 0.28 + 0.72 * smoothstep(0.04, 0.21, length(position) / distance_m);
	opacity *= focus * sight * edges * min(1.0, size / width + 0.18);
	vec3 exposure = sector_ambient * 0.69 + 0.31;
	if (kind == ASH) { exposure = mix(exposure, vec3(1.0), smoothstep(0.57, 1.02, light.r)); }
	pigment = max(vec3(0.0), light * exposure);
	profile = vec3(opacity, seed.w, rain ? 1.0 : 0.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float radial = length(p);
	float aa = clamp(fwidth(radial), 0.035, 0.39);
	float coverage;
	vec3 color = pigment;
	if (profile.z > 0.5) {
		// Narrow wet highlight at the leading end, evaporating tail behind it.
		float side = abs(p.x) * (1.02 + 0.26 * p.y);
		float taper = 1.0 - smoothstep(0.56, 1.0, abs(p.y));
		coverage = (1.0 - smoothstep(0.05, 0.81 + 0.3 * aa, side)) * taper;
		color *= 0.78 + 0.53 * (1.0 - p.y);
	} else if (kind == POLLEN) {
		float rim = 1.0 - smoothstep(0.0, 0.28, abs(radial - 0.52));
		color += vec3(0.22, 0.12, 0.014) * rim;
		coverage = 1.0 - smoothstep(0.19, 0.96, radial);
	} else {
		float contour = radial + (kind == SNOW ? 0.124 : 0.070) * sin(p.x * 7.0 + profile.y * 4.7) * sin(p.y * 6.0);
		if (kind == ASH || kind == SAND) {
			contour = mix(contour, max(abs(p.x), abs(p.y + 0.29 * p.x)), 0.52);
		}
		coverage = 1.0 - smoothstep(0.47 - 0.65 * aa, 0.83 + 0.33 * aa, contour);
	}
	ALBEDO = color;
	ALPHA = profile.x * coverage;
}
