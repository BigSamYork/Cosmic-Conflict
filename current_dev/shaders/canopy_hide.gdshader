shader_type spatial;
render_mode ambient_light_disabled, diffuse_lambert, specular_schlick_ggx;

#include "canopy_tissue.gdshaderinc"

global uniform vec3 sector_ambient;
global uniform vec3 sector_key;
instance uniform vec3 wrist_shift = vec3(0.0);
varying vec3 rest;
varying float occlusion;

void vertex() {
	rest = VERTEX;
	occlusion = COLOR.g;
	VERTEX += COLOR.b*wrist_shift;
}

void fragment() {
	float kind = COLOR.r;
	float plate = step(0.16,kind)*(1.0-step(0.48,kind));
	plate = max(plate,smoothstep(0.09,0.72,1.0-COLOR.a));
	float horn = step(0.48,kind)*(1.0-step(0.82,kind));
	float membrane = step(0.82,kind)*(1.0-step(0.96,kind));
	float pad = step(0.96,kind);
	float hard = plate+horn;
	float scale = 1.0+1.9*horn;
	float mottle = tissue(rest*vec3(0.74,0.49,0.67)*scale);
	float grain = tissue(rest*vec3(4.1,2.6,4.3)*scale+mottle);
	float veins = tissue(rest*vec3(1.9,0.47,1.7)+2.1*mottle);
	float pore = tissue(rest*13.7*scale+grain);
	float filtered = 1.0-smoothstep(0.035,0.3,length(fwidth(rest))*scale);
	float dark = 1.0-smoothstep(0.014,0.087,abs(veins-0.49));
	dark *= smoothstep(0.06,0.84,mottle)*(0.18+0.82*filtered);
	float flute = sin(UV.x*TAU*19.0+3.7*UV.y+3.39*mottle+1.19*grain);
	float striae = mix(0.13*(grain-0.5),0.069*flute,filtered);
	float crinkle = sin(57.0*UV.y+6.9*mottle+0.8*grain);
	float texture_weight = 0.69+0.36*mottle+0.22*grain+filtered*(0.22*pore-0.11);
	vec3 flesh = mix(vec3(0.047,0.027,0.021),vec3(0.226,0.101,0.068),mottle);
	flesh *= 1.0-0.19*dark;
	vec3 shell = mix(vec3(0.034,0.022,0.012),vec3(0.144,0.119,0.076),mottle);
	shell *= 0.74+0.28*UV.y+0.045*crinkle+striae;
	vec3 keratin = mix(vec3(0.039,0.026,0.021),vec3(0.547,0.414,0.247),
		smoothstep(0.063,0.93,UV.y+0.19*(mottle-0.5)))*(0.81+striae+0.24*grain);
	vec3 pigment = mix(flesh,shell,plate);
	pigment = mix(pigment,keratin,horn);
	pigment = mix(pigment,mix(vec3(0.069,0.025,0.022),vec3(0.291,0.112,0.081),mottle),pad);

	// Thin bays scatter the swamp light between the load-bearing rays.
	float rib = abs(sin(PI*UV.x));
	float thin = smoothstep(0.0,0.46,rib)*smoothstep(0.015,0.61,UV.y);
	float depth = (0.29+0.71*thin)*(1.0-0.24*dark);
	float bay = floor(UV.x);
	float origin = 0.13+0.171*sin(4.32*bay);
	float path = UV.y-origin;
	float line = fract(UV.x)-0.61*path+0.078*(mottle-0.5)+0.024*(grain-0.5);
	float aa = max(0.003,fwidth(UV.x));
	float cord = (1.0-smoothstep(0.001,0.005+aa,abs(line)))*(1.0-smoothstep(0.21,0.84,path));
	float branch = (1.0-smoothstep(0.0,0.003+aa,abs(line+0.32*(path-0.27))));
	branch *= smoothstep(0.24,0.29,path)*(1.0-smoothstep(0.32,0.73,path));
	depth *= 1.0-0.26*max(cord,branch)*min(1.0,0.023/aa);
	vec3 web = mix(vec3(0.036,0.016,0.014),vec3(0.175,0.077,0.038),depth);
	pigment = mix(pigment,web,membrane);
	pigment *= texture_weight*(0.48+0.52*occlusion);

	float relief = 0.029*grain+0.013*mottle+(0.009*pore+0.005*dark)*filtered;
	relief += hard*(0.044*striae+0.004*crinkle);
	vec3 n = skin_normal(VERTEX,normalize(NORMAL),relief/(scale+membrane));
	vec3 key = normalize((VIEW_MATRIX*vec4(sector_key,0.0)).xyz);
	float facing = clamp(dot(n,VIEW),0.0,1.0);
	float rim = pow(1.0-facing,3.9);
	float cosine = dot(n,key);
	float gloss = 0.21+0.08*plate+0.32*horn+0.41*pad+0.17*membrane;
	float light = 0.32+0.91*max(0.0,cosine);
	float reflection = pow(max(0.0,dot(n,normalize(key+VIEW))),mix(24.0,85.0,gloss));
	vec3 radiance = pigment*light;
	radiance += pigment*vec3(1.49,0.84,0.52)*depth*membrane*(0.43+max(-cosine,0.0));
	radiance += vec3(0.48,0.57,0.49)*(rim*0.137+reflection*0.52)*gloss;
	radiance *= mix(vec3(0.43),vec3(1.0),clamp(sector_ambient,vec3(0.0),vec3(1.0)));
	ALBEDO = pigment*0.47;
	NORMAL = n;
	ROUGHNESS = clamp(0.89+grain*0.16-gloss,0.24,0.85);
	SPECULAR = gloss;
	EMISSION = OUTPUT_IS_SRGB ? pow(radiance,vec3(1.0/2.2)) : radiance;
}
