shader_type spatial;
render_mode unshaded, cull_disabled;

uniform vec3 mouth;
uniform vec3 gate;
uniform vec3 tip;
uniform vec3 eye;
uniform float opened;
uniform float pulse;
uniform float sway;
uniform float aperture;
instance uniform float claw_index = -1.0;
varying vec3 fold_normal;
varying float lengthwise;

vec3 cubic(vec3 a, vec3 b, vec3 c, vec3 d, float t) {
	float u = 1.0-t;
	return u*u*u*a + 3.0*u*u*t*b + 3.0*u*t*t*c + t*t*t*d;
}

vec3 wrist_axis() {
	// Roll the four hooks into view as the pilot dodges the grasp.
	return normalize(normalize(eye-tip)+sway*vec3(0.21*sin(pulse*2.1),0.18*cos(pulse*2.6),0.0));
}

vec3 centerline(float s) {
	// Both curves are tangent to the puncture. Their control lengths scale
	// with extension, so the tip can retract all the way back to the glass.
	float approach = length(gate-mouth);
	vec3 through = normalize(gate-mouth+vec3(0.0,0.0,approach*0.41+0.0001));
	if (s < 0.36) {
		float t = s/0.36;
		float bell = sin(PI*t);
		vec3 surface = cubic(mouth, mouth+vec3(0,0.036,0.42)*approach,
			gate-through*approach*0.32, gate, t);
		return surface + vec3(0.023,0.057,0.0)*bell*bell*sin(5.0*t-pulse*4.4)*opened*sway;
	}
	float t = (s-0.36)/0.64;
	float reach = length(tip-gate);
	vec3 curve = cubic(gate, gate+through*reach*0.31, tip-wrist_axis()*reach*0.26, tip, t);
	vec2 dir = normalize((tip-gate).xy+vec2(0.00001,0.0));
	float bell = sin(PI*t);
	float wave = sin(6.43*t-pulse*3.35)*bell*bell;
	vec2 side = vec2(-dir.y,dir.x);
	curve.xy += side*min(reach*0.13,0.21)*wave*opened*sway;
	return curve;
}

vec3 hook(float s) {
	vec3 forward = wrist_axis();
	vec3 right = normalize(cross(vec3(0,1,0),forward));
	vec3 up = cross(forward,right);
	float flex = sin(4.71*claw_index+0.25);
	float twist = cos(3.61*claw_index+1.05);
	float angle = claw_index*PI*0.5 + 0.54 + 0.36*sin(pulse*2.0)*sway;
	angle += twist*0.31 + (0.39+0.41*flex)*s*s + 0.074*sin(claw_index*4.0+pulse*3.0);
	vec3 spoke = cos(angle)*right+sin(angle)*up;
	float flare = aperture*(1.0+0.27*twist);
	float reach = 1.0+0.18*flex+0.07*twist;
	// The short inner ramus folds first. A broader outer tine wraps it at
	// closure. All four roots stay buried within the muscular cuff.
	vec3 base = tip+spoke*0.045-forward*0.036;
	vec3 knuckle = tip+spoke*(0.119+0.063*flare)+forward*0.014;
	vec3 elbow = tip+spoke*(0.102+0.154*flare)+forward*0.193*reach;
	vec3 point = tip+spoke*(0.024+0.089*flare)+forward*(0.17-0.035*flare)*reach;
	return cubic(base,knuckle,elbow,point,s);
}

vec3 path_at(float s) {
	return claw_index < 0.0 ? centerline(min(s/0.84,1.0)) : hook(s);
}

void vertex() {
	float s = clamp(0.5-0.5*VERTEX.y,0.0,1.0);
	lengthwise = s;
	vec3 center = path_at(s);
	vec3 tangent = normalize(path_at(min(1.0,s+0.002))-path_at(max(0.0,s-0.002))+vec3(0,0,0.00001));
	vec3 across = normalize(cross(tangent,vec3(0.04,1.0,0.03)));
	vec3 up = cross(tangent,across);
	float angle = UV.x*TAU;
	vec3 normal = cos(angle)*across+sin(angle)*up;
	float radius;
	if (claw_index < 0.0) {
		float stretch = s / 0.84;
		float tendon = sin(6.0*angle+0.74*sin(4.0*angle)+stretch*4.0);
		radius = mix(0.088,0.046,stretch)*(1.0+0.039*sin(stretch*45.0-pulse*6.0)+0.058*tendon);
		radius += 0.046*(1.0-smoothstep(0.0,0.19,stretch));
		radius += 0.042*smoothstep(0.72,0.84,s);
		// Fold the last sixteen rings over the lip and back into the throat.
		// The ring at the bottom closes the lumen even during a head-on lunge.
		if (s >= 0.84) {
			float rim = (s-0.84)/0.16;
			vec3 axis = wrist_axis();
			vec3 right = normalize(cross(axis,vec3(0,1,0)));
			normal = right*cos(angle) + cross(axis,right)*sin(angle);
			float pleat = sin(9.0*angle+0.52*sin(5.0*angle)+0.6*sin(pulse*3.0));
			center = tip + axis * opened * (0.055+0.014*pleat)*sin(PI*rim);
			radius = (0.088 + 0.012*pleat*sin(PI*rim)) * (1.0-smoothstep(0.22,1.0,rim));
			float roll = 2.82 * smoothstep(0.1,0.86,rim);
			fold_normal = MODELVIEW_NORMAL_MATRIX*(cos(roll)*normal+sin(roll)*axis);
		}
		if (stretch > 0.36) { radius *= opened; }
	} else {
		float knuckle = 0.265+0.064*sin(3.6*claw_index);
		radius = mix(0.037,0.0004,pow(s,1.38))+0.024*(1.0-smoothstep(0.0,0.31,s));
		radius *= 1.0+0.26*exp(-148.0*(s-knuckle)*(s-knuckle))+0.059*cos(3.0*angle);
		radius *= (1.0+0.14*cos(4.6*claw_index))*opened;
		center = mix(tip,center,opened);
	}
	VERTEX = center+normal*radius;
	if (claw_index >= 0.0 || s < 0.84) { fold_normal = MODELVIEW_NORMAL_MATRIX*normal; }
}

#include "canopy_tissue.gdshaderinc"

void fragment() {
	// Use a circular sample domain so fibres wrap cleanly at the tube seam.
	float a = UV.x*TAU;
	float u = lengthwise;
	float root = smoothstep(0.0,0.24,u);
	vec3 rest = vec3(cos(a),sin(a),u)+claw_index*0.3;
	float folds = tissue(rest*vec3(4.8,4.8,7.1));
	float fleck = tissue(rest*vec3(13.9,13.9,66.0)+folds);
	float cord = 0.5+0.5*sin(a*7.0+2.4*u+2.94*folds);
	float fibre = sin(36.0*a+u*22.0+5.6*fleck+4.0*folds);
	vec3 flesh = mix(vec3(0.094,0.014,0.021),vec3(0.394,0.074,0.048),0.46*folds+0.38*cord);
	float recess = 1.0;
	float horn = 0.0;
	if (claw_index>=0.0) {
		horn = smoothstep(0.31,0.59,u+(folds-0.5)*0.24);
		vec3 keratin = mix(vec3(0.196,0.107,0.054),vec3(0.626,0.478,0.271),smoothstep(0.39,0.87,u));
		flesh = mix(flesh,keratin*(0.64+0.28*fleck+0.18*cord),horn);
		recess = 0.46+0.54*root;
	} else {
		float lip = smoothstep(0.855,0.91,u);
		float dark = smoothstep(0.891,0.955,u);
		flesh = mix(flesh,vec3(0.504,0.148,0.101)*(0.59+0.36*cord),lip);
		flesh = mix(flesh,vec3(0.014,0.0014,0.002),dark);
		recess = (0.19+0.81*root)*(1.0-0.57*dark);
	}
	flesh *= 0.78+0.32*fleck+0.08*fibre;
	vec3 n = normalize(fold_normal);
	if (dot(n,VIEW)<0.0) { n = -n; }
	vec3 facet = cross(dFdx(VERTEX),dFdy(VERTEX));
	facet *= inversesqrt(max(dot(facet,facet),1e-18));
	n = normalize(mix(n, dot(facet,VIEW)<0.0 ? -facet : facet, 0.39));
	n = skin_normal(VERTEX,n,0.00012*cord+0.00009*fleck+0.000018*fibre);
	vec3 key = normalize(vec3(-0.46,0.68,0.65));
	float gloss = pow(max(dot(n,normalize(key+VIEW)),0.0),mix(69.0,41.0,horn))*(0.27+0.31*fleck);
	float fresnel = pow(1.0-clamp(abs(dot(n,VIEW)),0.0,1.0),4.0);
	vec3 col = flesh*(0.32+0.85*max(dot(n,key),0.0));
	col += (vec3(0.98,0.86,0.78)*gloss+vec3(0.083,0.122,0.148)*fresnel)*(1.0-0.47*horn);
	col *= recess;
	ALBEDO = OUTPUT_IS_SRGB ? pow(col,vec3(1.0/2.2)) : col;
}
