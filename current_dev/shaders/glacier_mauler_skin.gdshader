shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, cull_disabled;

#include "canopy_tissue.gdshaderinc"

instance uniform float jaw_angle = 0.0;
global uniform vec3 sector_key;
global uniform vec3 sector_ambient;
varying vec3 rest;

void vertex() {
	rest = VERTEX;
	// The rows at each corner of the mouth follow the animated mandible.
	if (UV.y>1.5 && UV.y<3.5) {
		float angle = jaw_angle*smoothstep(2.0,3.0,UV.y);
		mat2 hinge = mat2(vec2(cos(angle),sin(angle)),vec2(-sin(angle),cos(angle)));
		vec2 pivot = vec2(-0.389,0.746);
		VERTEX.yz = pivot+hinge*(VERTEX.yz-pivot);
		NORMAL.yz = hinge*NORMAL.yz;
	}
}

void fragment() {
	vec3 n = normalize(NORMAL);
	if (dot(n,VIEW)<0.0) { n = -n; }
	float wet = COLOR.a;
	float pores = tissue(rest*47.0);
	float strain = tissue(rest*vec3(4.8,15.7,7.1));
	float fine = 1.0-smoothstep(0.016,0.068,length(fwidth(rest)));
	n = skin_normal(VERTEX,n,0.0051*strain+fine*0.0034*pores);
	vec3 pigment = pow(COLOR.rgb,vec3(2.2))*(0.78+0.38*strain+fine*0.22*(pores-0.5));
	vec3 key = normalize((VIEW_MATRIX*vec4(sector_key,0)).xyz);
	vec3 half_light = normalize(key+VIEW);
	float highlight = pow(max(dot(n,half_light),0.0),mix(18.0,92.0,wet));
	float edge = pow(1.0-clamp(dot(n,VIEW),0.0,1.0),3.2);
	float incident = clamp(dot(n,key),0.0,1.0);
	vec3 light = pigment*(vec3(0.332,0.365,0.397)+vec3(0.97,0.93,0.894)*incident);
	float fold = UV.y>1.5 && UV.y<3.5 ? 0.29+0.71*smoothstep(0.72,1.0,UV.x) : 1.0;
	if (UV.y>3.5 && UV.y<5.5) {
		float hair = 0.5+0.5*sin(UV.x*TAU*86.0+UV.y*8.0+strain*4.07);
		light *= 1.0+0.25*(hair-0.5)*fine;
	}
	if (UV.y>7.5 && UV.y<9.5) {
		// The nose leather is broken up by raised moist islands.
		float ridges = smoothstep(0.35,0.61,pores);
		light *= 0.63+0.45*ridges;
		highlight *= 0.38+0.57*ridges;
	}
	if (UV.y>9.5 || (UV.y>5.5 && UV.y<7.5)) {
		float pore = smoothstep(0.71,0.88,tissue(rest*vec3(18.0,28.0,17.0)));
		float nap = tissue(rest*vec3(93.0,81.0,15.0)+strain);
		float follicles = smoothstep(0.184,0.49,abs(rest.x))*smoothstep(1.72,2.34,rest.z);
		light *= 1.0+(0.57*(nap-0.5)-0.36*pore*follicles)*fine;
	}
	light += vec3(0.799,0.851,0.918)*(0.067*edge+0.29*highlight)*wet*(0.65+0.47*pores);
	light *= fold*mix(vec3(0.65),vec3(1.0),clamp(sector_ambient,vec3(0.0),vec3(1.0)));
	ALBEDO = pigment*0.48;
	NORMAL = n;
	ROUGHNESS = 0.81-0.64*wet;
	SPECULAR = 0.17+0.57*wet;
	EMISSION = OUTPUT_IS_SRGB ? pow(light,vec3(1.0/2.2)) : light;
}
