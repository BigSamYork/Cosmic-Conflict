shader_type spatial;
render_mode unshaded, cull_disabled;
#include "canopy_tissue.gdshaderinc"

global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
instance uniform vec3 bend = vec3(0.0);
uniform float age = 0.0;
uniform float wind : hint_range(0.0, 1.0) = 1.0;
varying vec3 normal_world;
varying vec3 comb;
varying vec3 root_space;

void vertex() {
	root_space = VERTEX;
	if (bend.z > 0.0) {
		// The centreline eases round a common bend in the bisecting
		// plane. Use its normal for each section and every lock, even
		// when a tip from the upper arm extends onto the forearm.
		float dist = (VERTEX.y+bend.y)*bend.z;
		float reach = abs(bend.y)>1.3 ? 1.93 : 1.283;
		if (abs(dist)<reach) {
			float s = sin(bend.x);
			float c = cos(bend.x);
			float t = dist/reach;
			mat2 basis = mat2(vec2(c,s),vec2(-s,c));
			vec2 centre = vec2(c*dist,-abs(s)*reach*0.5*(1.0+t*t));
			vec2 along = normalize(vec2(c,-abs(s)*t));
			mat2 turn = basis*mat2(along,vec2(-along.y,along.x));
			float fold = (1.0-abs(t))*(1.0-abs(t));
			float squash = 0.41*smoothstep(0.59,1.32,abs(bend.x))*fold;
			vec2 section = basis*centre+turn[1]*(VERTEX.z-min(VERTEX.z,0.0)*squash);
			VERTEX.yz = vec2(section.x/bend.z-bend.y,section.y);
			NORMAL.yz = turn*NORMAL.yz;
			TANGENT.yz = turn*TANGENT.yz;
		}
		root_space.y = dist;
	}
	float tip = max(0.0,UV.y);
	float sway = sin(age*3.7+root_space.y*1.9+root_space.z*0.83);
	float ripple = sin(age*2.15+root_space.x*2.91+root_space.z*1.447);
	// The fleece is tagged -1 and the lock roots 0. Only tips move.
	VERTEX += vec3(0.022+0.034*sway,0.016*ripple,-0.018*sway)*wind*tip*tip*smoothstep(0.21,0.63,COLOR.a);
	normal_world = normalize(MODEL_NORMAL_MATRIX*NORMAL);
	comb = normalize(mat3(MODEL_MATRIX)*TANGENT);
}

void fragment() {
	float tip = max(0.0,UV.y);
	float hair = step(-0.05,UV.y);
	float spread = fwidth(UV.x);
	float detail = 1.0-smoothstep(0.071,0.368,spread);
	float guard = hair*smoothstep(0.67,0.99,COLOR.a);
	float grain = tissue(root_space*11.2);
	float patches = tissue(root_space*2.65);
	float fluting = 0.5+0.5*cos(UV.x*29.7+tip*2.16+grain*2.43);
	float cover = 1.0-smoothstep(0.027,0.21,length(fwidth(root_space)));
	float undercoat = tissue(vec3(UV.x*362.0,UV.y*41.0,patches*5.7)+grain);
	// The silhouette is forked in the mesh. At close range split those
	// separate tips into filaments, merging them again below pixel size.
	if (hair>0.5 && fluting<(tip-0.12)*detail*0.729) {
		discard;
	}

	vec3 n = normalize(normal_world);
	vec3 along = normalize(comb);
	vec3 eye = normalize(mat3(INV_VIEW_MATRIX)*VIEW);
	vec3 key = normalize(sector_key);
	float cos_n = dot(n,key);
	float wrap = max(0.0,0.671*cos_n+0.329);
	float incidence = clamp(abs(dot(n,eye)),0.0,1.0);
	float edge = pow(1.0-incidence,2.93);
	vec3 half_vector = normalize(key+eye);
	float tangent = dot(along,half_vector);
	float sheen = pow(max(0.0,1.0-tangent*tangent),21.0)*max(0.0,dot(n,half_vector));
	float frost = smoothstep(0.13,0.91,n.y)*smoothstep(0.26,0.93,tip)*COLOR.a;
	float line = mix(0.817,1.127,fluting);
	float glint = pow(max(0.0,dot(n,half_vector)),79.0)*smoothstep(0.45,0.88,grain);
	float scatter = 0.787+0.173*patches+0.172*grain;
	float density = mix(1.0,0.68+0.281*smoothstep(0.0,0.82,tip),hair);
	float nap = mix(1.0,0.79+0.42*undercoat,cover*(1.0-hair));
	vec3 pigment = pow(COLOR.rgb,vec3(2.2))*scatter*density*mix(nap,line,detail*hair);
	pigment = mix(pigment,vec3(0.74,0.81,0.89),0.171*frost+0.093*guard*tip);
	vec3 color = pigment*(vec3(0.297,0.35,0.438)+vec3(0.866,0.866,0.843)*wrap);
	color += vec3(0.69,0.83,0.96)*(edge*(0.029+0.096*tip)+sheen*(0.013+0.037*tip)+glint*frost*0.138);
	color *= mix(vec3(0.61),vec3(1.0),clamp(sector_ambient,vec3(0.0),vec3(1.0)));
	ALBEDO = OUTPUT_IS_SRGB ? pow(color,vec3(1.0/2.2)) : color;
}
