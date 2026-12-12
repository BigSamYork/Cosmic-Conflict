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
	vec3 through = normalize(gate-mouth+vec3(0.0001));
	if (s < 0.36) {
		float t = s/0.36;
		vec3 surface = cubic(mouth, mouth+vec3(0,0.036,0.44)*length(gate-mouth),
			gate-through*length(gate-mouth)*0.26, gate, t);
		return surface + vec3(0.023,0.071,0.0)*sin(PI*t)*sin(PI*t)*sin(5.0*t-pulse*4.4)*opened*sway;
	}
	float t = (s-0.36)/0.64;
	float d0 = max(0.001,eye.z-gate.z);
	float d1 = max(0.001,eye.z-tip.z);
	vec2 start = (gate-eye).xy/d0;
	vec2 finish = (tip-eye).xy/d1;
	vec2 dir = normalize(finish-start+vec2(0.00001,0.0));
	vec2 side = vec2(-dir.y,dir.x);
	// Bend across the pilot's sight line so that foreshortening cannot turn
	// the soft wave into a sharp elbow when the wrist approaches the lens.
	float wave = sin(t*8.4-pulse*4.8)*sin(PI*t)*sin(PI*t);
	float amplitude = min(length(finish-start)*0.30,0.15)*opened*sway;
	vec2 sight = mix(start,finish,t)+side*amplitude*wave;
	float depth = mix(d0,d1,t*(0.9+0.1*t));
	return eye+vec3(sight*depth,-depth);
}

vec3 hook(float s) {
	vec3 forward = wrist_axis();
	vec3 right = normalize(cross(vec3(0,1,0),forward));
	vec3 up = cross(forward,right);
	float angle = claw_index*PI*0.5+0.46+0.47*sin(pulse*2.0)*sway;
	angle += 0.72*s*s + 0.09*sin(claw_index*4.0+pulse*3.0);
	vec3 spoke = cos(angle)*right+sin(angle)*up;
	// Each ivory hook opens knuckle first and bends its pointed end back
	// toward the other three. The four bases remain embedded in the oral bulb.
	vec3 base = tip+spoke*0.057-forward*0.018;
	vec3 knuckle = tip+spoke*(0.132+0.068*aperture)+forward*0.012;
	vec3 elbow = tip+spoke*(0.097+0.16*aperture)+forward*(0.156+0.009*claw_index);
	vec3 point = tip+spoke*(0.021+0.107*aperture)+forward*(0.168-0.042*aperture);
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
		radius = mix(0.088,0.046,stretch)*(1.0+0.081*sin(stretch*65.0-pulse*6.0));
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
		radius = (mix(0.033,0.0007,pow(s,1.66))+0.021*(1.0-smoothstep(0.0,0.32,s)))*opened;
		radius *= 1.0 + 0.32*exp(-140.0*(s-0.31)*(s-0.31)) + 0.055*sin(56.0*s);
		center = mix(tip,center,opened);
	}
	VERTEX = center+normal*radius;
	if (claw_index >= 0.0 || s < 0.84) { fold_normal = MODELVIEW_NORMAL_MATRIX*normal; }
}

void fragment() {
	vec3 n = normalize(fold_normal);
	float cord = pow(abs(cos(UV.x*TAU*3.0 + 1.1*sin(lengthwise*13.0-pulse*1.7))),6.0);
	vec3 flesh = mix(vec3(0.063,0.006,0.018),vec3(0.51,0.087,0.076),0.24+cord*0.65);
	float papilla = length((fract(vec2(UV.x*2.0,lengthwise*16.0)+0.5)-0.5)*vec2(2.8,1.0));
	flesh *= 0.76+0.24*smoothstep(0.05,0.17,papilla);
	// Keep the wet grain running along the shaft as it stretches through the pane.
	float fold = UV.x*TAU*13.0+lengthwise*7.0+1.6*sin(lengthwise*37.0-pulse*3.0);
	float fiber = sin(fold+0.7*sin(UV.x*TAU*5.0+lengthwise*91.0));
	float wrinkle = sin(5.0*fold+1.2*sin(lengthwise*143.0));
	flesh *= 0.93+0.11*fiber+0.08*wrinkle;
	n = normalize(n+vec3(0.048*fiber,0.028*wrinkle,0.0));
	if (claw_index >= 0.0) {
		float ridges = 0.5+0.5*cos(UV.x*TAU*7.0+lengthwise*5.0);
		flesh = mix(flesh,vec3(0.67,0.38,0.18),smoothstep(0.30,0.63,lengthwise));
		flesh = mix(flesh,vec3(1.0,0.86,0.59),smoothstep(0.49,0.86,lengthwise));
		flesh *= 0.61+0.39*ridges;
	} else if (lengthwise > 0.84) {
		float r = (lengthwise-0.84)/0.16;
		float cusp = abs(fract(UV.x*13.0+0.23*sin(UV.x*TAU*5.0))-0.5);
		float enamel = smoothstep(0.46,0.58,r)*(1.0-smoothstep(0.72,0.79,r+0.78*cusp));
		flesh = mix(flesh,vec3(0.018,0.001,0.004),smoothstep(0.31,0.64,r));
		flesh = mix(flesh,vec3(0.76,0.41,0.21),enamel);
	}
	vec3 key = normalize(vec3(-0.46,0.68,0.65));
	float gloss = pow(max(dot(n,normalize(key+VIEW)),0.0),49.0)*(0.63+0.22*fiber);
	vec3 col = flesh*(0.43+0.65*max(dot(n,key),0.0))+vec3(0.95,0.82,0.78)*gloss;
	col += vec3(0.27,0.59,0.65)*pow(1.0-clamp(abs(dot(n,VIEW)),0.0,1.0),4.0)*0.49;
	if (claw_index < 0.0) { col *= 0.14+0.86*smoothstep(0.0,0.22,lengthwise); }
	ALBEDO = OUTPUT_IS_SRGB ? pow(col,vec3(1.0/2.2)) : col;
}
