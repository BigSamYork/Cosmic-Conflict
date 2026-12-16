#include "palette.gdshaderinc"
global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
global uniform float graphics_tier;
#ifdef ROCK_FRAGMENT
uniform float effect_opacity = 1.0;
#endif
uniform sampler2D geology : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec4 seam_color : source_color;
uniform bool glacial = false;
uniform bool distant = false;
uniform int kind = 0; // Unworked stone, mineral, volatile or iron
uniform float formation = 0.0;
varying vec3 local;
varying vec3 material_normal;

void vertex() {
	local = VERTEX;
	material_normal = NORMAL;
}

// R is granular albedo, G is mineral concentration and B is signed relief.
// Project in object space so all of the deposits stay put during a tumble.
vec3 strata(vec3 p, vec3 weight) {
	return texture(geology, p.yz).rgb * weight.x
		+ texture(geology, p.xz).rgb * weight.y
		+ texture(geology, p.xy).rgb * weight.z;
}

void fragment() {
	float scale = length(MODEL_MATRIX[0].xyz);
	float drift = 0.5 + 0.5 * sin(0.71 * scale + formation * 2.17);
	vec3 p = local * (0.81 + 0.051 * formation) + vec3(formation * 0.37 + drift, formation * 0.21, 0.0);
	vec3 blend = abs(material_normal) + abs(local) * 0.13;
	vec3 w = pow(blend, vec3(2.96));
	w /= max(dot(w, vec3(1.0)), 0.001);
	vec3 ore = strata(p, w);
	float pixel = length(fwidth(local));
	float near_mix = 1.0 - smoothstep(0.007, 0.062, pixel);
	if (graphics_tier > 0.5 && (!distant || glacial)) {
		vec3 fine = strata(p.zxy * 3.73 + vec3(0.63, 0.11, 0.92), w.zxy);
		ore.rb += (fine.rb - 0.50) * vec2(0.47, 0.20) * near_mix;
		ore.g *= mix(1.0, 0.66 + 0.69 * fine.r, near_mix);
	}

	// Reconstruct the local slope on the actual, potentially sheared face.
	// Reduce subpixel slopes before normalization to keep distant rims quiet.
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 face = normalize(cross(dx, dy) + vec3(0.0000000001));
	if (dot(face, VIEW) < 0.0) { face = -face; }
	// Culling is disabled for thin secondary cuts. Keep the smoothed normal
	// in the face hemisphere instead of flipping it at a moving view angle,
	// which would flash bright triangular slivers on the unlit silhouette.
	vec3 smooth_n = normalize(NORMAL + vec3(0.00001));
	if (dot(smooth_n, face) < 0.0) { smooth_n = -smooth_n; }
	float fresh = UV.y;
	vec3 normal = normalize(mix(face, smooth_n, 0.72 - 0.61 * fresh));
	vec3 tx = cross(dy, face);
	vec3 ty = cross(face, dx);
	float area = dot(dx, tx);
	float height = ore.b + 0.042 * ore.g;
	vec3 slope = (tx * dFdx(height) + ty * dFdy(height)) * sign(area) / max(abs(area), 0.00000001);
	slope *= scale * (0.004 + 0.0061 * near_mix);
	normal = normalize(normal - slope * min(1.0, 0.64 / max(0.001, length(slope))));
	vec3 n = normalize(mat3(INV_VIEW_MATRIX) * normal);
	vec3 key = normalize(sector_key + vec3(0.00001));
	vec3 eye = mat3(INV_VIEW_MATRIX) * VIEW;
	float cavity = smoothstep(0.22, 0.51, ore.b);
	float buried = (0.59 + 0.41 * cavity) * mix(0.27, 1.0, UV.x);
#ifdef ROCK_FRAGMENT
	buried = max(buried, 0.56);
#endif
	float facing = clamp(dot(n, eye), 0.0, 1.0);
	float sunlight = clamp(dot(n, key), 0.0, 1.0);
	float gloss = max(dot(n, normalize(eye + key + vec3(0.00001))), 0.0);
	float backscatter = pow(1.0 - facing, 3.0);
	// Larger beds interrupt the fine repeating field. Thick lenses survive
	// mip filtering at range without outlining every fracture in the rock.
	float grain = clamp((ore.r - 0.22) * 1.61, 0.0, 1.0);
	float seam = smoothstep(0.12, 0.70, ore.g);
	float bedding = 0.5 + 0.5 * sin(5.2 * p.x + 4.9 * p.y - 2.3 * p.z + 2.34 * ore.r);
	float shoulder = smoothstep(0.49, 0.78, bedding + 0.23 * grain);
	float far_seam = smoothstep(0.037, 0.164, ore.g) * shoulder;
	float trace = mix(seam, far_seam, smoothstep(0.012, 0.13, pixel));
	vec3 basalt = mix(vec3(0.092,0.086,0.079), vec3(0.26,0.237,0.221), grain);
	basalt *= 0.73 + 0.43 * drift;
	basalt *= 0.74 + 0.48 * ore.b;
	basalt *= mix(0.78, 1.08, bedding + 0.17 * fresh);
	vec3 paint = basalt;
	vec3 glow = vec3(0.0);
	float rough = 0.94;
	if (formation == 4.0 || formation == 5.0) {
		float saddle = 1.0 - smoothstep(0.06, 0.33, abs(local.x + (formation == 5.0 ? 0.15 : -0.09)));
		buried *= mix(1.0, 0.45 + grain * 0.24, saddle);
	} else if (formation == 6.0) {
		float depth = dot(local, normalize(vec3(-0.49, 0.32, 0.81)));
		float fracture = smoothstep(0.50, 0.545, depth);
		buried *= 1.0 - 0.34 * exp(-abs(depth - 0.488) * 32.0);
		paint *= 1.0 + fracture * (0.065 + 0.27 * grain);
	} else if (formation == 7.0 || formation == 3.0) {
		float layers = local.y + (formation == 7.0 ? 0.081 * local.x : 0.13 * local.z) + 0.027 * ore.b;
		buried *= 1.0 - exp(-abs(layers + 0.049) * 23.0) * 0.59;
		rough -= smoothstep(0.03, 0.20, layers) * 0.12;
	}
	if (glacial) {
		// Frost persists in shadowed recesses. The broken edges expose
		// translucent blue ice instead of a uniformly white outer shell.
		float frost = clamp(0.27 + 0.69 * (1.0 - UV.x) + 0.53 * grain - 0.26 * seam, 0.0, 1.0);
		paint = mix(vec3(0.040, 0.086, 0.129), vec3(0.51, 0.62, 0.69), frost);
		paint *= 0.59 + 0.61 * ore.b;
		float fracture = clamp(fresh * 0.82 + seam * 0.75, 0.0, 1.0);
		vec3 ice = vec3(0.34,0.69,0.93);
		glow = ice * (0.084 * backscatter + 0.24 * pow(gloss, 67.0)) * (0.16 + fracture * 0.84);
		glow += ice * 0.054 * fracture * (1.0 - frost);
		rough = 0.71 - 0.27 * fracture;
	}
	if (kind == 1) {
		float deposit = clamp(trace * (0.48 + 0.91 * shoulder) + 0.17 * shoulder * grain, 0.0, 1.0);
		vec3 metal = mix(seam_color.rgb, vec3(1.0,0.61,0.14), 0.73);
		vec3 amber = mix(vec3(0.26,0.095,0.024), metal, 0.38 + 0.48 * grain);
		paint = mix(paint, amber, deposit);
		glow += metal * deposit * (0.12 + 0.31 * pow(gloss, 39.0));
		rough = 0.91 - 0.44 * deposit;
	} else if (kind == 2) {
		float crack = smoothstep(0.14, 0.92, trace) * (0.43 + 0.57 * shoulder);
		vec3 vapor = mix(vec3(0.31,0.041,0.68), seam_color.rgb, 0.54 * grain);
		paint = mix(paint, vec3(0.088,0.033,0.107), 0.41 * trace);
		glow += vapor * crack * (0.58 + 0.38 * grain);
	} else if (kind == 3) {
		float rust = smoothstep(0.22, 0.95, grain * 0.52 + bedding * 0.72) * (0.61 + 0.39 * cavity);
		paint = mix(basalt * 0.61, vec3(0.31,0.089,0.031), rust);
		glow *= 0.17;
		rough = 0.97;
	} else if (!glacial) {
		paint = mix(paint, paint * (0.64 + 0.77 * seam_color.rgb), 0.32);
	}
#ifdef ENTRY_HEAT
	vec3 radius = normalize(mat3(MODEL_MATRIX) * local);
	atmospheric_stone(local, radius, n, ore, grain, seam, cavity, paint, glow, rough);
#endif
	vec3 ambient = mix(vec3(0.047,0.041,0.039), vec3(0.126,0.146,0.183), n.y * 0.5 + 0.5);
	vec3 color = paint * (ambient + vec3(1.15,1.08,0.99) * sunlight) * buried;
	color += vec3(0.84,0.93,1.0) * pow(gloss, 22.0) * (1.0 - rough) * 0.16 * cavity;
	color += glow;
	color *= sector_ambient;
	if (distant) {
		color *= 1.0 - (glacial ? 0.40 : 0.64) * smoothstep(200.0, 920.0, length(VERTEX));
	}
	color = highlight_rolloff(color);
	ALBEDO = paint * 0.66;
	NORMAL = normal;
	ROUGHNESS = rough;
	SPECULAR = 0.0;
	EMISSION = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
#ifdef ROCK_FRAGMENT
	ALPHA = effect_opacity;
#endif
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * max(dot(NORMAL,LIGHT),0.0) / PI;
}
