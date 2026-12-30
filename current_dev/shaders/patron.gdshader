shader_type spatial;
render_mode unshaded, cull_disabled;
#include "res://shaders/patron_wear.gdshaderinc"

// Painted diffuse, eyelid and phoneme swatches share a registered UV atlas.
// Silhouette, lighting, jaw, wrists, fingers and props move on the 3D rig.
uniform sampler2D costume : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D uniforms : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D profiles : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D faces : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 eye_a;
uniform vec2 eye_b;
uniform vec2 mouth;
uniform float blink;
uniform float speech;
uniform float attention;
uniform float gaze;
uniform float prop_focus;
uniform float accent;
uniform float phase;
uniform bool local_cast = false;
uniform bool outrider = false;
uniform bool flight_cut = false;
uniform sampler2D skin_atlas : source_color, filter_linear, repeat_disable;
uniform sampler2D fine_grain : repeat_enable, filter_linear_mipmap;
varying vec3 side_uv;

void vertex() {
	side_uv = CUSTOM0.xyz;
}

float oval(vec2 p, vec2 centre, vec2 axes) {
	return 1.0 - smoothstep(.45, 1., length((p - centre) / axes));
}

void fragment() {
	vec2 p = UV * vec2(2022., 778.);
	float part = UV2.x;
	float role = UV2.y;
	// The old assay pick and geode share the skinned hand mesh in legacy rigs.
	if (role > 1.5 && role < 2.5 && part > 1.5 && part < 3.5) { discard; }
	vec3 painted = texture(costume, UV).rgb;
	bool mask = role > .5 && role < 1.5;
	// Body, sleeve and prop UVs use distinct swatches beneath a moving hand.
	if (part > 4.5 && part < 5.5) {
		float inside = mask ? smoothstep(280., 326., p.y) : smoothstep(370., 430., p.y);
		if (role > 1.5 && role < 2.5) {
			inside = max(inside, smoothstep(344.,377.,p.y) * oval(p, vec2(1262.,375.), vec2(138.,74.)));
		}
		painted = mix(painted, texture(uniforms, UV).rgb, inside);
		if (local_cast) {
			// Register the front of the clean work coat below the old neck
			// painting. The prospector's original beard extends down to 408.
			float seam = role < .5 ? 366. : role < 1.5 ? 365. : role < 2.5 ? 416. : 345.;
			float centre = role < .5 ? 258. : role < 1.5 ? 764. : role < 2.5 ? 1259. : 1766.;
			float inset = 1. - smoothstep(70., 116., abs(p.x - centre));
			float row = seam + abs(p.y - seam) * .69;
			vec3 jacket = texture(uniforms, vec2(p.x, row) / vec2(2022.,778.)).rgb;
			painted = mix(painted, jacket, inset * (1. - smoothstep(seam - 4., seam + 20., p.y)));
		}
	}
	if (mask && part > .5 && part < 1.5 && p.y > 285.) {
		painted = texture(uniforms, UV).rgb;
	}
	if ((part > 5.5 && part < 6.5) || (part > 12.5 && part < 13.5)) {
		vec2 arm = p;
		if (role < .5 && p.x < 112. && p.y > 580.) {
			arm.y = mix(580. - (p.y - 580.) * .65, p.y, smoothstep(87.,112.,p.x));
		}
		if (role < .5 && p.x > 350. && p.y < 497.) {
			float shoulder = 392. + (p.y - 370.) * .54;
			arm.x = shoulder - abs(shoulder - arm.x);
		}
		if (role < .5 && p.x > 294. && p.x < 353. && p.y > 542.) { arm.x = 353. + (353. - p.x); }
		if (mask && p.x < 720. && p.y > 551.) { arm.y = 551. - (p.y - 551.) * .61; }
		if (role > 1.5 && role < 2.5 && p.x >= 1461. && p.y > 551.) { arm.x = 1461. - (p.x - 1461.); }
		arm.y = 613. - abs(613. - arm.y);
		painted = texture(costume, arm / vec2(2022.,778.)).rgb;
		if (role > 2.5 && p.x < 1785. && p.y > 515.) {
			// The cup conceals a short strip of the medic's sleeve.
			float seam = smoothstep(515., 550., p.y) * smoothstep(1646., 1680., p.x);
			float x = 1659. - abs(p.x - 1711.) * .6;
			painted = mix(painted, texture(costume, vec2(x, arm.y) / vec2(2022.,778.)).rgb, seam);
		}
	}
	if (part > 7.5 && part < 8.5) {
		// The courier's resting glove is behind the mug in the elevation.
		vec2 glove = vec2(356. + (p.x - 258.) * .55, 577. + (p.y - 572.) * .72);
		painted = texture(costume, glove / vec2(2022., 778.)).rgb;
	} else if (part > 6.5 && part < 7.5) {
		if (role < .5 && p.y > 503.) {
			// Build a complete brushed-metal wall, including the part of the
			// illustrated flask that was occluded by the original fingers.
			float band = smoothstep(503., 516., p.y) * (1. - smoothstep(602., 615., p.y));
			vec2 spun = vec2(333. + sin(p.x * .12) * 3., 515. + mod(p.y, 77.));
			vec3 steel = texture(costume, spun / vec2(2022.,778.)).rgb;
			steel *= .64 + .50 * smoothstep(0., 1., abs(NORMAL.z));
			painted = mix(painted, steel, band);
		}
		if (mask && p.x > 700. && p.x < 830. && p.y < 593.) {
			float under = smoothstep(700.,733.,p.x) * (1. - smoothstep(806.,830.,p.x)) * (1. - smoothstep(584.,593.,p.y));
			vec2 lid = vec2(677. + (p.x - 741.) * .46, p.y);
			painted = mix(painted, texture(costume, lid / vec2(2022.,778.)).rgb, under);
		}
		if (role > 2.5 && p.y > 493.) {
			vec2 panel = vec2(1908. + (p.x - 1909.) * .48, 510. - (p.y - 518.) * .47);
			painted = mix(painted, texture(costume, panel / vec2(2022.,778.)).rgb, smoothstep(493.,520.,p.y));
		}
	}
	if (part > .5 && part < 1.5) {
		float eyes = max(oval(p, eye_a, vec2(26., 14.)), oval(p, eye_b, vec2(23., 14.)));
		float lips = oval(p, mouth, vec2(39., 28.));
		float level = max(blink * eyes, speech * lips);
		if (mask) {
			vec2 d = p - vec2(775., 251.);
			float slit = oval(vec2(d.x, d.y - d.x * .21), vec2(0.), vec2(64., 20.));
			level = slit * (.25 + .75 * speech) * attention;
			painted += vec3(.95, .23, .006) * slit * (.22 * accent + .5 * speech) * exp(-.05*abs(d.x - sin(phase*2.)*35.));
		} else {
			// Let the eyes lead a turn. Limit the offset to the visible
			// iris so the painted lids still register on their joints.
			vec2 socket = length(p - eye_a) < length(p - eye_b) ? eye_a : eye_b;
			vec2 d = p - socket;
			float lid = (eye_b.y - eye_a.y) / max(eye_b.x - eye_a.x, 1.);
			float pupil = oval(vec2(d.x, d.y - d.x * lid), vec2(0.), vec2(13., 6.));
			float travel = 2.1 * gaze + prop_focus;
			vec2 offset = vec2(travel, travel * lid + prop_focus * 1.8) * (1. - blink) * pupil;
			painted = texture(costume, UV - offset / vec2(2022., 778.)).rgb;
		}
		painted = mix(painted, texture(faces, UV).rgb, level);
	}
	vec3 n = normalize(NORMAL);
	if (n.z < 0.) { n = -n; }
	float rim = pow(1.0 - abs(n.z), 2.0);
	vec3 shade = COLOR.rgb;
	if (!OUTPUT_IS_SRGB) { shade = pow(shade, vec3(2.2)); }
	float fill = .53 + .33 * dot(n, normalize(vec3(-.45, .65, .54)));
	vec3 side = shade * fill;
	if (side_uv.z > .0 && part < 11.5) {
		side = mix(side, texture(profiles, side_uv.xy).rgb, side_uv.z);
	}
	if (part > 6.5 && part < 7.5) {
		// The tablet, case and steel mug catch long reflections of the
		// brass rail and the windows behind the table as the wrist turns.
		float streak = pow(max(0., cos(11. * n.x + 4. * n.y)), 8.);
		float brushed = fract(sin(dot(floor(p * vec2(.1, 1.)), vec2(15.11,6.32))) * 37413.);
		side *= .92 + .16 * brushed;
		side += mix(vec3(.27,.142,.042), vec3(.18,.26,.33), smoothstep(-.2,.6,n.x)) * streak;
	}
	vec3 col = mix(side, painted, COLOR.a);
	if (mask && part > 6.5 && part < 7.5 && !local_cast) {
		col *= 1. - .59*oval(p, vec2(739., 546.), vec2(71., 37.));
	}
	if (outrider && part > 6.5 && part < 7.5) {
		float fingers = smoothstep(506., 526., p.y) * (1. - smoothstep(595., 614., p.y));
		col *= 1. - .66 * fingers * (1. - smoothstep(314., 347., p.x));
	}
	if (part > 19.5) {
		float grain = texture(fine_grain, p*.0067).r;
		float sun = max(0., dot(n, normalize(vec3(-.43,.72,.67))));
		float crease = .8 + .17*sin(p.x*.51 + p.y*.087 + grain*3.);
		vec3 leather = vec3(.052,.037,.029)*crease*(.54+grain);
		float t = side_uv.x;
		float joint = min(abs(t-.54),abs(t-.73));
		vec3 nail = vec3(.49,.22,.136);
		vec3 skin = vec3(.31,.124,.064) * (.54 + .71*grain) * (.94+.16*crease);
		skin *= .69 + .31*smoothstep(.004,.039,joint);
		skin = mix(skin,nail,.65*smoothstep(.72,.83,t)*smoothstep(.3,.76,side_uv.z));
		float exposed = part > 20.5 ? 0. : smoothstep(.36,.40,t);
		col = mix(leather,skin,exposed) * (.25 + .78*sun + .12*n.z);
		col += vec3(.041,.079,.12)*rim*max(.0,n.x) + vec3(.035,.021,.009)*pow(sun,6.);
		if (OUTPUT_IS_SRGB) { col = pow(col, vec3(.455)); }
	} else if (part > 17.5) {
		float grain = texture(fine_grain, p * .01).r;
		float diffuse = max(0., dot(n, normalize(vec3(-.3,.8,.67))));
		float sheen = pow(max(0., dot(n, normalize(vec3(-.39,.6,.85)))), 16.);
		vec3 glove = part > 18.5 ? vec3(.27,.212,.13) : vec3(.045,.034,.024);
		col = glove * (.34 + diffuse) * (.46 + grain) + vec3(.045,.052,.066)*rim;
		col += vec3(.16,.13,.083)*sheen;
		if (OUTPUT_IS_SRGB) { col = pow(col, vec3(.455)); }
	} else if (part > 15.5) {
		float grain = texture(fine_grain, p * .013).g;
		float key = max(0., dot(n, normalize(vec3(-.52,.69,.61))));
		float sheen = pow(max(0., dot(n, normalize(vec3(-.18,.52,.83)))), 14.);
		vec3 shell = mix(vec3(.018,.026,.060), vec3(.096,.064,.15), .45 + .43*n.x);
		if (part > 16.5) { shell = vec3(.39,.235,.47); }
		col = shell * (.48 + key) * (.65 + .67*grain);
		col += vec3(.31,.64,.68) * (.46*sheen + .35*rim*max(.0,-n.x));
		if (OUTPUT_IS_SRGB) { col = pow(col, vec3(.455)); }
	} else if (part > 13.5) {
		float t = side_uv.x;
		float grain = texture(fine_grain, p * .013).g;
		float lit = max(0., dot(n, normalize(vec3(-.44,.79,.42))));
		float padding = 0.;
		float stitch = 0.;
		float crease = 0.;
		if (part > 14.5) {
			float joint = min(abs(t-.5), abs(t-.75));
			padding = (1. - smoothstep(.035, .105, joint)) * smoothstep(.13,.8, side_uv.z);
			crease = (1. - smoothstep(.0, .038, abs(joint - .067))) * .66;
			stitch = (1. - smoothstep(.01, .16, abs(side_uv.y-.62))) * smoothstep(-.2,.1,cos(t*96.)) * (1. - smoothstep(.67,.83,t));
		}
		col = mix(vec3(.073,.036,.015), vec3(.018,.013,.01), padding);
		col *= (.33 + 1.6*lit) * (.51 + .96*grain) * (1. - crease);
		col += vec3(.28,.163,.061)*stitch + vec3(.15,.083,.046)*pow(lit,9.) + vec3(.03,.042,.051)*rim;
		if (OUTPUT_IS_SRGB) { col = pow(col, vec3(.455)); }
		// Register the compressed leather continuously across the knuckles.
		// The padded tips keep the cylindrical shading from their own normals.
		vec2 patch = vec2(217. + 28.*sin(.025*(p.x-208.) + .009*(p.y-555.)), 565. + 29.*sin(.029*(p.y-557.)));
		vec3 hide = texture(costume, patch / vec2(2022.,778.)).rgb;
		float palm = part > 14.5 ? 1. - smoothstep(.12, .52, t) : 1.;
		col = mix(col, hide * (.46 + .95*lit), .76*palm);
	} else if (local_cast && part > 4.5 && part < 5.5) {
		vec2 socket = role < .5 ? vec2(260.,302.) : role < 1.5 ? vec2(764.,317.) :
			role < 2.5 ? vec2(1250.,347.) : vec2(1766.,310.);
		col *= 1. - .63 * oval(p, socket, vec2(128., 99.));
	} else if (part > 11.5) {
		bool sleeve = part > 12.5;
		float axis = sleeve ? side_uv.x : side_uv.z;
		float along = side_uv.x;
		float digit = sleeve ? 0. : side_uv.y;
		float tip = smoothstep(.62, .91, along) * digit;
		vec3 detail = texture(fine_grain, p * .004).rgb;
		vec2 skin_uv = vec2(334., 439.) + 5. * vec2(sin(dot(p, vec2(.061, .013))), cos(dot(p, vec2(.021, .057))));
		vec3 skin = texture(skin_atlas, skin_uv / 1024.).rgb;
		if (OUTPUT_IS_SRGB) { skin = pow(skin, vec3(2.2)); }
		float diffuse = max(0., dot(n, normalize(vec3(-.59,.68,.64))));
		float bounce = max(0., dot(n, vec3(.85,.32,.18)));
		if (role > 2.5) {
			// Fine directional pelage thins into warm, rounded digital pads.
			float fibre = texture(fine_grain, vec2(p.x * .0016, (p.y + .19 * p.x + detail.r) * .012)).r;
			vec3 fur = mix(skin, vec3(.245, .193, .148), .84) * (.38 + fibre * .87 + detail.b * .22);
			vec3 pad = skin * vec3(.92,.62,.62);
			skin = mix(fur, pad, smoothstep(.11, .87, digit) * .59 + .4 * tip);
			skin += vec3(.085,.064,.043) * rim * (1. - digit);
			skin = mix(skin, vec3(.77,.54,.38), smoothstep(.94, 1., along) * digit * .72);
		} else {
			float forearm = 1. - smoothstep(44., 133., axis);
			float crease_axis = dot(p, p.x < 1300. ? vec2(-.061, .055) : vec2(.067, .036));
			float folds = pow(max(0., cos(crease_axis * 6.2 + detail.r)), 5.);
			vec3 brown = vec3(.233, .088, .048);
			skin = mix(skin, brown, .26 + .28 * forearm);
			skin *= 1. - forearm * (.17 * folds + .27 * detail.g);
			float crease = exp(-pow(abs(fract(along * 9. + .09 * detail.r) - .52) * 6., 2.));
			skin *= (.69 + .43 * detail.b) * (1. - .58 * digit * crease);
			skin *= mix(vec3(1.), vec3(1.19, .88, .8), tip);
		}
		vec3 tissue = skin * (vec3(.18,.14,.13) + diffuse * vec3(1.02,.92,.79) + bounce * vec3(.12,.26,.20));
		tissue += vec3(.052,.033,.021) * pow(max(0., dot(n, normalize(vec3(-.34,.48,.82)))), 22.) * (.37 + tip);
		// Match the actual jacket dye on both sides of the opening, then
		// fade its reflected colour out along the exposed arm, not the fingers.
		vec2 swatch = role < 2.5 ? (p.x < 1300. ? vec2(1085.,524.) : vec2(1452.,533.))
			: (p.x < 1900. ? vec2(1713.,575.) : vec2(1982.,559.));
		vec3 fabric = texture(costume, (swatch + 3. * (detail.rg - .5)) / vec2(2022.,778.)).rgb;
		if (OUTPUT_IS_SRGB) { fabric = pow(fabric, vec3(2.2)); col = pow(col, vec3(2.2)); }
		vec3 reflected = mix(skin, fabric, role < 2.5 ? .30 : .39) * (.36 + .27 * detail.r);
		if (sleeve) {
			float thread = smoothstep(.20, .32, side_uv.z) * (1. - smoothstep(.32, .46, side_uv.z));
			col = mix(col, reflected, smoothstep(-50., 13., axis));
			col += vec3(.066,.042,.021) * thread * smoothstep(-.74,.01,side_uv.y);
			col *= 1. - .25 * smoothstep(.60, .95, side_uv.z);
		} else {
			float feather = smoothstep(9., role < 2.5 ? 67. : 51., axis + 5. * (detail.r - .5));
			col = mix(reflected, tissue, max(feather, digit));
		}
		if (OUTPUT_IS_SRGB) { col = pow(col, vec3(.455)); }
	} else if (local_cast && part > 10.5) {
		// Retain the painted knuckle detail under each character's skin tone.
		vec3 skin = texture(skin_atlas, vec2(342., 440.) / 1024.).rgb;
		float value = dot(col, vec3(.26, .61, .13));
		float base = OUTPUT_IS_SRGB ? .48 : .2;
		col = mix(col, skin * clamp(value / base, .15, 1.42), .68);
	}
	col *= .92 + .10 * n.z + .10 * attention;
	col += vec3(.08,.22,.33) * (.05 + attention * .25) * rim * max(-n.x,0.);
	if ((part > 1.5 && part < 4.5) || (part > 6.5 && part < 7.5)) {
		float glint = pow(max(0., dot(n, normalize(vec3(.55, .55, .75)))), 20.);
		col += vec3(1., .73, .35) * glint * (.12 + .4 * attention + .42 * prop_focus);
	}
	if (role > 1.5 && role < 2.5) {
		float bounce = oval(p, vec2(1322.,452.), vec2(149.,142.));
		col += vec3(.009,.08,.17) * bounce * prop_focus * accent;
	}
	if (role > 2.5) {
		col += vec3(.007,.033,.05) * accent * oval(p, vec2(1802.,310.), vec2(75.,60.));
	}
	if (flight_cut) {
		// A narrow window reflection travels over the shoulder as the body
		// turns. Separate the key from the old front-projected illustration.
		if (OUTPUT_IS_SRGB) { col = pow(max(col, vec3(0.)), vec3(2.2)); }
		float key = max(0., dot(n, normalize(vec3(-.62, .69, .42))));
		float edge = rim * max(0., n.x + .18 * n.y);
		col *= vec3(.78,.77,.81) + vec3(.37,.25,.16) * key;
		col += vec3(.035,.16,.155) * edge * (.74 + .36 * attention);
		if (part > .5 && part < 1.5 && !local_cast) {
			vec2 along = normalize(eye_b - eye_a);
			vec2 delta = p - .5 * (eye_a + eye_b);
			vec2 face = vec2(dot(delta, along), dot(delta, vec2(-along.y, along.x)));
			col = patron_wear(col, face * (mask ? 1.38 : 96. / length(eye_b - eye_a)), 24. + role, mask);
			if (mask) {
				vec2 lens = p - vec2(775.,251.);
				lens.y -= lens.x * .21;
				lens.x -= gaze * 23.;
				col += vec3(.94,.54,.15) * oval(lens, vec2(0.), vec2(9.,4.)) * (.5 + speech);
			} else {
				vec2 socket = length(p-eye_a) < length(p-eye_b) ? eye_a : eye_b;
				vec2 reflection = socket + vec2(2.1 * gaze + prop_focus - 2., -1.6 + prop_focus * 1.8);
				float open = 1. - blink;
				col += vec3(.042,.027,.015) * oval(p, socket, vec2(26.,12.)) * open;
				col += vec3(.36,.29,.185) * oval(p, reflection, vec2(2.1,1.7)) * open;
			}
		}
		if (OUTPUT_IS_SRGB) { col = pow(max(col,vec3(0.)),vec3(1./2.2)); }
	}
	ALBEDO = col;
}
