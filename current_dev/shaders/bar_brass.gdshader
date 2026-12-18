shader_type spatial;
render_mode unshaded;
uniform sampler2D paint : source_color, filter_linear_mipmap, repeat_disable;
uniform vec2 centre;
varying vec2 projected;
void vertex() {
	projected = (centre + vec2(-VERTEX.x,-VERTEX.y) * 880.) / vec2(2022., 778.);
}
void fragment() {
	ALBEDO = texture(paint, projected).rgb;
}
