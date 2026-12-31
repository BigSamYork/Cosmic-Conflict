shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
uniform sampler2D wear : repeat_enable, filter_linear_mipmap;
uniform sampler2D jacket : source_color, filter_linear_mipmap, repeat_disable;
uniform mat4 shoulders;
uniform bool drape = false;
uniform bool seam = false;
uniform bool undershirt = false;
uniform vec2 sample_at;
uniform vec2 origin;
uniform float hem;
uniform float clean_row;
uniform bool soft = false;
uniform bool flight_cut = false;
uniform vec2 cut;
uniform float blink;
uniform float look;
varying vec2 weave;
varying vec2 cloth;
varying vec2 local;

void vertex() {
	weave = (VERTEX.xy + VERTEX.z * vec2(.47, .18)) * .007;
	local = VERTEX.xy;
	if (drape) {
		float anchor = smoothstep(73., 179., -VERTEX.y);
		VERTEX = mix(VERTEX, (shoulders * vec4(VERTEX, 1.)).xyz, anchor);
		NORMAL = normalize(mix(NORMAL, mat3(shoulders) * NORMAL, anchor));
	}
	cloth = (VERTEX.xy + VERTEX.z * vec2(.18, -.54)) * .0034 + cut;
	if (soft && UV.x < .28) {
		float fold = sin(VERTEX.x * .096 + cut.y * 12.) + .6 * cos(VERTEX.z * .14 + VERTEX.x * .062);
		VERTEX.y += fold * 1.5 * smoothstep(28., 72., VERTEX.y);
	}
}

void fragment() {
	// Both counter and dining room use the painted portrait's warm key and cool rim.
	vec3 n = normalize(NORMAL);
	float patina = texture(grain, weave).r;
	vec3 detail = texture(wear, cloth).rgb;
	float relief = soft ? detail.r : detail.b;
	vec2 slope = vec2(dFdx(relief), dFdy(relief));
	if (UV.x < .8) {
		n = normalize(n - vec3(slope * (soft ? 1.55 : 1.02), 0.));
	}
	float key = max(0., dot(n, normalize(vec3(-.62, .76, .32))));
	float edge = pow(1. - abs(n.z), 2.);
	float glint = pow(max(0., dot(n, normalize(vec3(.42, .53, .75)))), 26.);
	vec3 pigment = COLOR.rgb;
	if (UV.x < .8) {
		float stain = smoothstep(.23, .79, detail.g);
		pigment *= mix(vec3(1.), vec3(.55, .41, .29), stain);
		pigment *= soft ? .47 + detail.r * 1.04 : .59 + detail.b * .81;
		pigment += vec3(.29, .23, .16) * smoothstep(.64, .87, detail.b) * (soft ? .16 : .92);
	}
	vec3 col = pigment * (.34 + .94 * key) * (.59 + .84 * patina);
	if ((seam || drape) && UV.x < .27) {
		vec2 offset = -local;
		float lower = drape ? smoothstep(81., 191., offset.y) : smoothstep(hem - 12., hem + 26., offset.y);
		vec2 at = sample_at + offset * (seam ? vec2(.32, .54) : vec2(.51, .34));
		vec2 garment = origin + offset;
		garment.y = max(garment.y, clean_row + abs(garment.y - clean_row) * .69);
		if (undershirt) {
			garment.x = clamp(garment.x, 1738., 1804.);
			garment.y = clamp(garment.y, 351., 386.);
		}
		vec3 fabric = texture(jacket, at / vec2(2022., 778.)).rgb;
		vec3 coat = texture(jacket, garment / vec2(2022., 778.)).rgb;
		if (OUTPUT_IS_SRGB) {
			fabric = pow(fabric, vec3(2.2));
			coat = pow(coat, vec3(2.2));
		}
		float coverage = seam ? .68 : .08 + .44 * lower;
		col = mix(col, fabric * (.40 + .33 * key + .39 * detail.r), coverage);
		col = mix(col, coat * (.49 + .34 * lower + .24 * detail.r), lower);
	}
	float finish = (seam || drape) ? .12 : 1.;
	col += vec3(1., .63, .28) * glint * (soft ? .05 : .16 + UV.x) * finish;
	col += vec3(.21, .36, .51) * edge * max(0., n.x) * finish;
	if (UV.x > .8) { col = pigment * 1.4; }
	if (!FRONT_FACING) { col *= .09; }
	if (!seam && !undershirt && UV.x < .7) {
		float stitching = smoothstep(.74,.96,texture(grain, weave * 3.7).b);
		col *= (.78 + .31 * relief) * vec3(1.,.96,.89);
		col += vec3(.34,.16,.046)*edge*max(0.,-n.x) + vec3(.075,.12,.135)*edge*max(0.,n.x);
		col += vec3(.12,.082,.054)*stitching*key*(soft ? .36 : .82);
	}
	if (flight_cut && drape && UV.x < .7) {
		float thread = 1. - smoothstep(.6, 2.3, abs(length(vec2(local.x*.84,local.y+27.))-58.));
		col += (vec3(.074,.225,.196) * max(0., n.x) * edge
			+ vec3(.28,.134,.04) * thread * key) * smoothstep(-170.,-108.,local.y);
	}
	if (UV.x > .7 && UV.x < .74) {
		vec2 eye = vec2(abs(local.x + 4. * look) - 23., local.y + 1.);
		eye.y -= .17 * eye.x;
		float lid = max(0., 1. - blink);
		float span = max(0., 1. - pow(abs(eye.x) / 13., 1.65));
		float slit = 1. - smoothstep(0., 1.6, abs(eye.y) + .055 * eye.x * eye.x - 5.3 * lid * span);
		float halo = exp(-length(eye * vec2(.7, 1.25)) * .125);
		col = vec3(.001, .002, .003) + lid * (vec3(.64, 1.8, .22) * slit + vec3(.13, .58, .05) * halo);
	}
	ALBEDO = OUTPUT_IS_SRGB ? pow(col, vec3(1. / 2.2)) : col;
}
