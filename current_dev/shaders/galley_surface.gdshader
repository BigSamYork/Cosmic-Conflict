shader_type spatial;
render_mode diffuse_burley;

uniform sampler2D steel : repeat_enable, filter_linear_mipmap;
uniform sampler2D timber : repeat_enable, filter_linear_mipmap;
uniform sampler2D residue : repeat_disable, filter_linear, hint_default_black;
uniform float seconds;
uniform float rinse;
uniform float flow;
varying vec3 point;
varying vec3 face;

void vertex() {
	point = VERTEX;
	face = NORMAL;
}

float hash(vec2 p) {
	vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	vec3 n = abs(normalize(face));
	vec2 uv = n.y > max(n.x,n.z) ? point.xz : (n.x > n.z ? point.zy : point.xy);
	float type = UV.x;
	vec3 base = COLOR.rgb;
	float rough = 0.46;
	float metal = 0.0;
	float relief = 0.0;
	float shine = 0.0;
	vec3 glow = vec3(0.0);
	if (type < 0.10) {
		// Teak slats set into the steel drainboard.
		vec3 oak = texture(timber, uv * vec2(1.7, 1.05)).rgb;
		base *= 0.11 + 1.06 * oak;
		rough = 0.22 + oak.g * 0.29;
		relief = oak.b * 0.00048;
		shine = 0.12;
	} else if (type < 0.36) {
		// Warm copper, cold steel and enameled panels. Scuffing cuts
		// through the polish and breaks up the reflected strip lights.
		float wear = texture(steel, uv * 3.13).g;
		float brush = texture(steel, uv * vec2(2.4, 12.7)).r;
		base *= 0.37 + 1.21 * wear + 0.22 * brush;
		metal = type > 0.23 ? 0.64 : 0.18;
		rough = clamp(0.55 - 0.24 * wear - 0.21 * brush, 0.18, 0.6);
		shine = type > 0.23 ? 0.81 : 0.24;
		relief = 0.00023 * wear + 0.00008 * brush;
	} else if (type < 0.48) {
		metal = 0.16;
		rough = 0.17;
		shine = 0.41;
	} else if (type < 0.58) {
		float grain = texture(steel, uv * 9.17).r;
		vec2 knit = sin(uv * 2940.0);
		float near = 1.0 - smoothstep(0.0007, 0.002, length(fwidth(uv)));
		float weave = knit.x * knit.y * near;
		base *= 0.74 + 0.56 * grain + 0.083 * weave;
		relief = 0.00023 * grain + weave * 0.000026;
		rough = 0.59;
	} else if (type < 0.67) {
		rough = 0.21;
		shine = 0.11;
		if (type > 0.63) {
			// RGBA stores grease, food variety, last wet stroke and grain.
			vec2 plate = point.xz / 0.264 + 0.5;
			vec2 grain = texture(steel, point.xz * 7.5).bg;
			vec4 food = texture(residue, plate + (grain - 0.45) * 0.012);
			float amount = food.r * (1.0 - rinse);
			float edge = smoothstep(0.0, 0.18, amount);
			vec3 sauce = mix(vec3(0.41,0.054,0.011), vec3(0.58,0.22,0.016), smoothstep(0.15,0.27,food.g));
			sauce = mix(sauce, vec3(0.12,0.16,0.012), smoothstep(0.43,0.54,food.g));
			sauce = mix(sauce, vec3(0.22,0.061,0.014), smoothstep(0.74,0.84,food.g));
			sauce *= 0.43 + 0.68 * food.a + 0.25 * amount;
			base = mix(base, sauce, edge * (0.43 + 0.57 * smoothstep(0.1,0.6,amount)));
			float wet = step(0.002,food.b) * exp(-max(0.0, seconds - 75.0 * food.b) * 1.32);
			vec2 foam = plate * 66.0;
			float radius = 0.13 + 0.32 * hash(floor(foam));
			float circle = length(fract(foam) - 0.5) / radius;
			float bubbles = 1.0 - smoothstep(0.09, 0.48, abs(circle - 0.82));
			float soap = wet * (0.45 + 0.55 * bubbles) * (1.0 - rinse);
			base = mix(base, mix(vec3(0.12,0.47,0.54),vec3(0.66,0.95,1.0),bubbles), soap);
			relief = 0.00084 * amount + soap * 0.0005;
			rough += 0.2 * amount - 0.07 * wet;
			float d = length(point.xz + vec2(0.046,0.022));
			float splash = flow * exp(-d * 15.0);
			float ring = 0.5 + 0.5 * cos(453.0 * d - 32.0 * seconds);
			base = mix(base, vec3(0.12,0.61,0.73), splash * ring);
			relief += 0.0013 * splash * ring;
		}
	} else if (type < 0.8) {
		vec2 grid = uv * 380.0;
		float hole = (1.0 - smoothstep(0.12, 0.39, length(fract(grid) - 0.5))) * hash(floor(grid));
		base *= 1.0 - 0.71 * hole;
		relief = (1.0 - hole) * 0.0011;
		rough = 0.77;
	} else {
		glow = base * 2.3;
	}
	vec3 normal = normalize(NORMAL);
	vec3 u = cross(dFdy(VERTEX), normal);
	vec3 v = cross(normal, dFdx(VERTEX));
	float area = dot(dFdx(VERTEX), u);
	vec3 slope = (dFdx(relief) * u + dFdy(relief) * v) * sign(area) / max(abs(area), 1e-9);
	NORMAL = normalize(normal - slope * 0.65 / (1.0 + length(slope)));
	vec3 bounce = mat3(INV_VIEW_MATRIX) * reflect(-VIEW, NORMAL);
	float warm = smoothstep(0.91,0.97,abs(bounce.z)) * (0.21 + 0.79 * smoothstep(-0.27, 0.24, bounce.x));
	float cold = smoothstep(0.88,0.99,abs(bounce.x));
	vec3 glint = vec3(0.36,0.16,0.053) * warm + vec3(0.041,0.12,0.17) * cold;
	glow += shine * (0.079 + sqrt(base)) * glint;
	ALBEDO = OUTPUT_IS_SRGB ? pow(base, vec3(1.0 / 2.2)) * 0.75 : base;
	EMISSION = glow;
	ROUGHNESS = rough;
	METALLIC = metal;
}
