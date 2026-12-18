shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

// Coordinates stay attached to the local model as the diners move, the
// tray sways, and the glasses pass from the bar to the pilot to the table.
uniform sampler2D timber : repeat_enable, filter_linear_mipmap;
uniform sampler2D panel : repeat_enable, filter_linear_mipmap;
uniform sampler2D grime : repeat_enable, filter_linear_mipmap;
uniform sampler2D deck : repeat_enable, filter_linear_mipmap;
varying vec3 p;
varying vec3 n;

void vertex() {
	p = VERTEX;
	n = NORMAL;
}

void fragment() {
	float finish = UV.x;
	vec3 pigment = COLOR.rgb;
	vec3 a = abs(n);
	vec2 uv = a.y > max(a.z, a.x) ? p.xz : (a.x > a.z ? p.zy : p.xy);
	vec3 glow = vec3(0.0);
	float rough = 0.57;
	float metal = 0.02;
	float varnish = 0.0;
	float relief = 0.0;
	vec3 patina = texture(grime, uv * vec2(0.69, 0.95)).rgb;
	float dirt = dot(patina, vec3(0.5, 0.3, 0.2));
	vec3 fine = texture(grime, uv * vec2(6.1, 4.7)).gbr;
	float close = 1.0 - smoothstep(0.0035, 0.013, length(fwidth(uv)));
	if (finish >= 0.85) {
		glow = pigment * (finish > 0.92 ? 3.1 : 1.38);
		pigment *= 0.12;
	} else if (finish >= 0.70) {
		// Dyed hide, worn at the folds and sewn in a diamond pattern.
		vec2 loop = fract(vec2(uv.x + uv.y, uv.x - uv.y) * 4.2);
		vec2 fold = smoothstep(vec2(0.0), vec2(0.16), min(loop, 1.0 - loop));
		float puff = fold.x * fold.y;
		vec2 thread = vec2(sin(uv.x * 829.0), sin(uv.y * 865.0));
		pigment *= (0.44 + dirt * 0.42 + fine.b * 0.52 + thread.x * thread.y * 0.09 * close) * (0.58 + 0.42 * puff);
		rough = 0.44 + 0.21 * fine.g + 0.08 * puff;
		relief = puff * 0.0031 + fine.b * 0.00094;
	} else if (finish >= 0.64) {
		vec3 tile = texture(deck, uv * vec2(0.42, 0.27)).rgb;
		float grating = smoothstep(0.1, 0.6, tile.b);
		pigment *= (0.11 + tile.r * 0.8 + tile.g * 0.36) * (0.52 + dirt * 0.67 + fine.g * 0.20);
		rough = 0.28 + 0.22 * dirt + 0.13 * tile.g;
		metal = 0.39;
		varnish = 0.19;
		relief = grating * 0.005 + fine.g * 0.00064 + patina.r * 0.001;
	} else if (finish >= 0.56) {
		// End checks, dark stain and a scuffed layer of shellac.
		vec3 t = texture(timber, uv * vec2(0.71, 1.26)).rgb;
		float fibres = texture(timber, uv * vec2(1.66, 3.4)).g;
		pigment *= vec3(1.18, 0.88, 0.69) * (0.17 + t.g * 0.94 + fibres * 0.38 + dirt * 0.29);
		rough = clamp(0.12 + 0.24 * (1.0 - t.r) + 0.26 * patina.r, 0.17, 0.59);
		relief = 0.0017 * t.r + fibres * 0.0008;
		varnish = 0.34;
	} else if (finish >= 0.40) {
		// Tinted bottle glass and polished helmet visors.
		float rim = pow(1.0 - clamp(dot(VIEW, NORMAL), 0.0, 1.0), 3.0);
		rough = 0.12 + 0.08 * fine.b;
		metal = 0.25;
		pigment *= (0.64 + 0.2 * fine.r);
		pigment += vec3(0.03, 0.08, 0.10) * rim;
		glow = 0.17 * pigment * (1.0 - rim);
		varnish = 1.16;
	} else if (finish >= 0.24) {
		// Scratches expose cooler base metal through the copper plating.
		vec3 worn = texture(panel, uv * 1.17).rgb;
		float loss = smoothstep(0.1, 0.37, worn.b);
		float brush = texture(grime, uv * vec2(1.05, 12.17)).g;
		float stain = smoothstep(0.29, 0.78, 0.55 * patina.r + 0.45 * fine.g);
		pigment = mix(pigment, vec3(0.12, 0.15, 0.15), 0.48 * loss);
		pigment *= (0.25 + 1.24 * stain + 0.28 * brush);
		metal = 0.73 - 0.12 * stain;
		rough = 0.18 + 0.19 * brush + 0.19 * stain;
		relief = -0.0016 * loss + 0.0012 * stain + 0.00045 * brush;
		varnish = 0.89;
	} else if (finish >= 0.16) {
		pigment *= 0.32 + 1.05 * dirt + 0.26 * fine.r;
		rough = 0.35 + 0.29 * fine.b;
		metal = 0.27;
		varnish = 0.17;
		relief = 0.00079 * fine.r;
	} else {
		pigment *= 0.73 + 0.29 * dirt + 0.14 * fine.r;
		relief = 0.00032 * fine.g;
	}
	// Differentiate the relief in the actual projected basis so bevels,
	// cylinders and tabletops all respond to the moving lights.
	vec3 up = normalize(NORMAL);
	vec3 dx = dFdx(VERTEX);
	vec3 dy = dFdy(VERTEX);
	vec3 across = cross(dy, up);
	vec3 along = cross(up, dx);
	float det = dot(dx, across);
	vec3 slope = sign(det) * (dFdx(relief) * across + dFdy(relief) * along) / max(abs(det), 1e-8);
	NORMAL = normalize(up - slope * 0.83 / (1.0 + length(slope)));
	// Hints of the warm galley and cool observation windows in polished edges.
	vec3 reflection = mat3(INV_VIEW_MATRIX) * reflect(-VIEW, NORMAL);
	float horizon = 1.0 - smoothstep(0.28, 0.86, abs(reflection.y));
	float pane = smoothstep(0.50, 0.89, abs(reflection.x));
	float bar = smoothstep(0.72, 0.99, -reflection.z) * (0.65 + 0.35 * sin(reflection.x * 68.0));
	glow += (vec3(0.08, 0.18, 0.27) * pane + vec3(0.58, 0.22, 0.05) * bar) * horizon * varnish * (0.04 + sqrt(pigment));
	ALBEDO = OUTPUT_IS_SRGB ? pow(pigment, vec3(1.0/2.2)) * 0.88 : pigment;
	EMISSION = OUTPUT_IS_SRGB ? pow(glow, vec3(1.0/2.2)) * 0.93 : glow;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = 0.43;
}
