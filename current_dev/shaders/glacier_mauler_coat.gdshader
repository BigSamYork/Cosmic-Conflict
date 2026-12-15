shader_type spatial;
render_mode unshaded, cull_disabled;
#include "canopy_tissue.gdshaderinc"

global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
uniform float age = 0.0;
uniform float wind : hint_range(0.0, 1.0) = 1.0;
varying vec3 normal_world;
varying vec3 comb;
varying vec3 root_space;

void vertex() {
	root_space = VERTEX;
	float tip = max(0.0,UV.y);
	float sway = sin(age*3.7+VERTEX.y*1.9+VERTEX.z*0.83);
	float ripple = sin(age*2.15+VERTEX.x*2.91+VERTEX.z*1.447);
	// The fleece is tagged -1 and the lock roots 0. Only tips move.
	VERTEX += vec3(0.022+0.034*sway,0.016*ripple,-0.018*sway)*wind*tip*tip;
	normal_world = normalize(MODEL_NORMAL_MATRIX*NORMAL);
	comb = normalize(mat3(MODEL_MATRIX)*TANGENT);
}

void fragment() {
	float tip = max(0.0,UV.y);
	float hair = step(-0.05,UV.y);
	float spread = fwidth(UV.x);
	float detail = 1.0-smoothstep(0.019,0.16,spread);
	float guard = hair*smoothstep(0.67,0.99,COLOR.a);
	float grain = tissue(root_space*11.2);
	float patches = tissue(root_space*2.65);
	float fluting = 0.5+0.5*cos(UV.x*39.7+tip*2.16+grain*1.13);
	float cover = 1.0-smoothstep(0.027,0.21,length(fwidth(root_space)));
	float undercoat = tissue(vec3(UV.x*362.0,UV.y*41.0,patches*5.7)+grain);
	// The silhouette is forked in the mesh. At close range split those
	// separate tips into filaments, merging them again below pixel size.
	if (hair>0.5 && detail>0.42 && tip>0.23 && fluting<(tip-0.23)*detail*0.84) {
		discard;
	}

	vec3 n = normalize(normal_world);
	vec3 along = normalize(comb);
	vec3 eye = normalize(mat3(INV_VIEW_MATRIX)*VIEW);
	vec3 key = normalize(sector_key);
	float cos_n = dot(n,key);
	float wrap = max(0.0,0.78*cos_n+0.22);
	float incidence = clamp(abs(dot(n,eye)),0.0,1.0);
	float edge = pow(1.0-incidence,2.93);
	vec3 half_vector = normalize(key+eye);
	float tangent = dot(along,half_vector);
	float sheen = pow(max(0.0,1.0-tangent*tangent),21.0)*max(0.0,dot(n,half_vector));
	float frost = smoothstep(0.13,0.91,n.y)*smoothstep(0.26,0.93,tip)*COLOR.a;
	float line = mix(0.66,1.22,fluting);
	float glint = pow(max(0.0,dot(n,half_vector)),79.0)*smoothstep(0.45,0.88,grain);
	float scatter = 0.69+0.22*patches+0.21*grain;
	float density = mix(0.99,0.62+0.46*smoothstep(0.0,0.82,tip),hair);
	float nap = mix(1.0,0.81+0.38*undercoat,cover*(1.0-hair));
	vec3 pigment = pow(COLOR.rgb,vec3(2.2))*scatter*density*mix(nap,line,detail*hair);
	pigment = mix(pigment,vec3(0.74,0.81,0.89),0.49*frost+0.18*guard*tip);
	vec3 color = pigment*(vec3(0.34,0.389,0.439)+vec3(0.96,0.95,0.92)*wrap);
	color += vec3(0.69,0.83,0.96)*(edge*(0.037+0.146*tip)+sheen*(0.036+0.116*tip)+glint*frost*0.47);
	color *= mix(vec3(0.61),vec3(1.0),clamp(sector_ambient,vec3(0.0),vec3(1.0)));
	ALBEDO = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
}
