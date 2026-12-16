shader_type spatial;
render_mode cull_disabled, ambient_light_disabled, diffuse_lambert;
#include "palette.gdshaderinc"
#include "arrival_curve.gdshaderinc"
#include "plume.gdshaderinc"

global uniform vec3 sector_key;
global uniform vec3 sector_ambient;
global uniform float graphics_tier;
uniform bool ice = false;
uniform bool debris = false;
uniform float power : hint_range(0.0, 1.2) = 1.0;
uniform float effect_opacity = 1.0;
varying vec3 local;
varying vec3 world_normal;
varying flat float seed;

void vertex() {
	seed = fract(float(INSTANCE_ID) * 0.618034 + 0.311);
	if (debris) {
		VERTEX.x += (0.11 + 0.32 * seed) * VERTEX.z;
		VERTEX.y += (0.44 * seed - 0.22) * VERTEX.x;
	} else if (ice) {
		VERTEX.xz += vec2(-0.29, 0.43) * (seed - 0.5) * VERTEX.y;
	}
	local = VERTEX;
	// MultiMesh stretches fresh slabs vertically as the pressure rises.
	// Transform normals with the inverse scale so vertical streaks don't
	// turn into black stripes on an otherwise sunlit fracture plane.
	mat3 frame = mat3(MODEL_MATRIX);
	vec3 scale2 = max(vec3(0.00000001), vec3(dot(frame[0], frame[0]), dot(frame[1], frame[1]), dot(frame[2], frame[2])));
	world_normal = normalize(frame * (NORMAL / scale2));
	VERTEX = arrival_local_position(VERTEX, MODEL_MATRIX);
}

void fragment() {
	if (effect_opacity < 0.998 && arrival_coverage_sample(FRAGCOORD.xy) > effect_opacity) {
		discard;
	}
	vec3 n = normalize(world_normal);
	vec3 sun = normalize(sector_key);
	vec3 eye = mat3(INV_VIEW_MATRIX) * VIEW;
	vec3 spec = normalize(sun + eye);
	float facing = abs(dot(n, eye));
	float rim = pow(1.0 - facing, 2.81);
	float diffuse = max(dot(n, sun), 0.0);
	float slope = n.y * 0.5 + 0.5;
	vec3 p = local * (ice ? vec3(2.11, 4.29, 2.0) : vec3(1.36, 1.08, 1.12));
	vec2 sample_at = p.xz + vec2(-0.561, 0.684) * p.y + seed * 13.73;
	float broad = plume_noise(sample_at * 0.82);
	float streak = plume_noise(sample_at * 3.28 + broad);
	float grain = 0.5;
	float detail = 1.0 - smoothstep(0.031, 0.18, length(fwidth(p)));
	if (graphics_tier > 0.5) {
		grain = mix(grain, plume_noise(sample_at * 27.1 + 0.38 * streak), detail);
	}
	vec3 base;
	vec3 light;
	float gloss;
	if (ice) {
		// Deep, newly exposed faces retain a blue core. Snow adheres to
		// old rough upper surfaces and gathers over cloudy sheets of air.
		float depth = debris ? 0.38 : clamp(1.0 - local.y, 0.0, 1.0);
		float trapped = smoothstep(0.61, 0.86, streak * 0.42 + broad * 0.48 + grain * 0.21);
		float grain_line = abs(0.52 * streak + 0.44 * broad + 0.094 * grain - 0.511);
		float fissure = (1.0 - smoothstep(0.009, 0.042, grain_line)) * detail;
		float frost = smoothstep(0.72, 1.026, slope * 0.49 + (1.0 - depth) * 0.31 + 0.39 * broad);
		float thickness = smoothstep(0.04, 0.77, depth + 0.312 * (streak - 0.55));
		vec3 body = mix(vec3(0.18, 0.366, 0.487), vec3(0.361, 0.57, 0.688), 1.0 - thickness);
		base = mix(body, COLOR.rgb, debris ? 0.147 : 0.423);
		base *= (0.721 + 0.193 * streak + 0.177 * broad + 0.134 * grain);
		base = mix(base, vec3(0.739, 0.832, 0.88), frost * (0.49 + 0.46 * grain));
		base += vec3(0.217, 0.31, 0.347) * (0.42 * trapped + 0.46 * fissure);
		float bounce = (0.57 + 0.36 * diffuse + 0.136 * slope) * (0.93 + 0.07 * grain);
		float transmission = pow(max(0.0, dot(-sun, eye)), 2.73);
		float shine = pow(max(dot(n, spec), 0.0), 37.0);
		gloss = 0.186 + 0.39 * frost + 0.131 * broad;
		float edge = (1.0 - frost * 0.63) * (0.247 * rim + 0.226 * transmission + 0.222 * shine);
		light = base * bounce + vec3(0.41, 0.759, 0.879) * edge * (1.0 - 0.321 * thickness);
	} else {
		bool pane = UV.y > 0.4;
		bool steel = UV.y > 0.24 && !pane;
		float grit = mix(0.979, 0.807 + 0.269 * grain, detail);
		float occlusion = debris ? 1.0 : 0.572 + 0.428 * smoothstep(-2.35, -0.61, local.y);
		float shine = pow(max(dot(n, spec), 0.0), steel ? 28.0 : 19.0);
		float wear = smoothstep(0.57, 0.81, streak + 0.271 * (grain - 0.52));
		base = COLOR.rgb * grit * (0.852 + 0.224 * broad);
		if (pane) {
			// Reflected skyline traverses the sloping windshield as the car
			// rolls. Expose just enough dim interior behind the smoked glass.
			vec3 ray = reflect(-eye, n);
			float skyline = plume_noise(ray.xz * 7.23 + 0.734 * local.y) * 0.19;
			float sky = smoothstep(-0.173, 0.312, ray.y - skyline);
			float cloud = plume_noise(ray.xz * 3.28 + ray.y * vec2(5.731, 7.91));
			float reflection = 0.147 + 0.551 * rim;
			float glare = pow(max(dot(ray, sun), 0.0), 29.0);
			float glint = (1.0 - smoothstep(0.026, 0.14, abs(ray.y + 0.12))) * 0.137;
			vec3 sky_tint = mix(vec3(0.251, 0.336, 0.42), vec3(0.648, 0.754, 0.82), cloud);
			vec3 tint = mix(vec3(0.17, 0.127, 0.124), sky_tint, sky);
			float dirt = smoothstep(0.66, 1.08, grain + 0.29 * (streak - 0.5));
			light = mix(base * 0.47, tint, reflection + 0.218 * sky) * (1.0 - 0.11 * dirt);
			light += vec3(0.71, 0.793, 0.86) * (0.72 * glare + glint);
			gloss = 0.128 + 0.052 * streak;
		} else {
			float scrape = smoothstep(0.768, 0.86, grain + 0.197 * (streak - 0.5));
			base *= (1.0 - wear * (steel ? 0.099 : 0.127));
			base = mix(base, vec3(0.574, 0.542, 0.498), scrape * 0.201);
			light = base * (0.39 + 0.73 * diffuse + 0.148 * slope) * occlusion;
			light += vec3(0.68, 0.71, 0.79) * (shine + 0.41 * rim) * (steel ? 0.448 : 0.118);
			gloss = steel ? 0.32 + 0.173 * wear : 0.54 + 0.251 * wear;
		}
	}
	vec3 lit = light * sector_ambient;
	if (!ice) {
		float lamp = debris ? UV.x : UV.x * power;
		lit = mix(lit, COLOR.rgb * (1.31 + 0.11 * grain), min(1.0, lamp * 1.36));
		if (debris) {
			lit += vec3(1.0, 0.44, 0.112) * lamp * (0.48 + 0.454 * seed);
		}
	}
	EMISSION = palette_to_output(highlight_rolloff(max(lit, vec3(0.0))));
	ALBEDO = palette_to_output(base) * (debris || ice ? 0.158 : 0.31);
	ROUGHNESS = gloss;
	SPECULAR = 0.264;
}
