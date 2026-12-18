shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, fog_disabled;

uniform vec3 ocean : source_color;
uniform vec3 land : source_color;
uniform float phase;
uniform float clouds;
uniform float banding;
uniform bool sun = false;

float hash(vec3 p) {
	p = fract(p * .1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y)*p.z);
}
float mist(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.-2.*f);
	vec2 u = vec2(1.,0.);
	return mix(mix(mix(hash(i),hash(i + u.xyy),f.x),mix(hash(i + u.yxy),hash(i+u.xxy),f.x),f.y),
		mix(mix(hash(i+u.yyx),hash(i+u.xyx),f.x),mix(hash(i+u.yxx),hash(i+1.),f.x),f.y),f.z);
}
float terrain(vec3 p) {
	float h = 0.;
	float k = .5;
	for (int i = 0; i < 6; i++) {
		h += mist(p)*k;
		p = p.zxy * 2.08 + vec3(1.5,3.13,5.);
		k *= .53;
	}
	return h;
}
void fragment() {
	vec3 p = normalize((INV_VIEW_MATRIX * vec4(NORMAL,0.)).xyz);
	float spin = phase + TIME * .038;
	p.xz = mat2(vec2(cos(spin), sin(spin)),vec2(-sin(spin),cos(spin))) * p.xz;
	float f = terrain(p*3. + phase);
	float w = terrain(p*8. + vec3(f*2.,.0, TIME*.012));
	float rim = 1. - max(0.,dot(NORMAL,VIEW));
	if (sun) {
		ALBEDO = mix(ocean,land,smoothstep(.23,.76,.5*(f+w))) * (1.6 - .72*rim);
	} else {
		float latitude = abs(p.y);
		float h = mix(.68*f + .32*w, terrain(vec3(phase,p.y*20. + f*1.2,w)),banding);
		vec3 soil = mix(ocean,land*(.55+.68*w), smoothstep(.44,.54,h));
		soil = mix(soil,vec3(.91,.94,1.), clouds * smoothstep(.57,.72,w+.2 * pow(latitude,5.)));
		float day = smoothstep(-.13,.82,dot(NORMAL, normalize(vec3(-.75,.52,.44))));
		ALBEDO = soil * (.055 + 1.07*day) + mix(vec3(.018,.04,.1),land, .58) * pow(rim,3.) * (.25+day);
	}
}
