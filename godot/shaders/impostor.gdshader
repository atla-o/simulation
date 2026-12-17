shader_type spatial;
render_mode cull_disabled, unshaded, depth_prepass_alpha, shadows_disabled;

// Hemi-octahedral atlas. Eight yaw columns, four elevation rows.
// UV (0,0) of a cell is the lower left of that view.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 grid = vec2(8.0, 4.0);

varying vec3 tint;
varying vec2 frame_uv;
varying vec3 view_dir;

vec2 hemi_oct(vec3 n) {
	float m = abs(n.x) + abs(n.y) + abs(n.z);
	vec2 p = n.xz / max(m, 0.0001);
	return p * 0.5 + 0.5;
}

void vertex() {
	tint = COLOR.rgb;
	// The atlas stores the crown tip at the top of each cell. Godot samples V from the bottom.
	frame_uv = vec2(UV.x, 1.0 - UV.y);
	vec3 origin = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float sx = length(MODEL_MATRIX[0].xyz);
	float sy = length(MODEL_MATRIX[1].xyz);
	vec3 to_cam = CAMERA_POSITION_WORLD - origin;
	view_dir = normalize(to_cam);
	vec3 up = vec3(0.0, 1.0, 0.0);
	vec3 right = cross(up, view_dir);
	if (dot(right, right) < 0.0001) {
		right = vec3(1.0, 0.0, 0.0);
	}
	right = normalize(right);
	up = normalize(cross(view_dir, right));
	vec3 world = origin + right * VERTEX.x * sx + up * VERTEX.y * sy;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
	NORMAL = to_cam;
}

void fragment() {
	vec2 oct = clamp(hemi_oct(view_dir), vec2(0.001), vec2(0.999));
	vec2 cell = clamp(floor(oct * grid), vec2(0.0), grid - vec2(1.0));
	vec2 local_uv = mix(vec2(0.06), vec2(0.94), frame_uv);
	vec2 uv = (cell + local_uv) / grid;
	vec4 tex = texture(atlas, uv);
	if (tex.a < 0.35) {
		discard;
	}
	vec3 ink = tint;
	if (dot(ink, vec3(1.0)) < 0.05) {
		ink = vec3(0.12, 0.22, 0.1);
	}
	// Same idea as the near crown: dark bark low, the photo tint on the leaves,
	// held down so the far stand is not lighter than the meshes.
	float shade = clamp(dot(tex.rgb, vec3(0.2, 0.7, 0.1)) * 3.2, 0.28, 1.0);
	float crown = smoothstep(0.05, 0.22, frame_uv.y);
	vec3 bark = vec3(0.2, 0.13, 0.07);
	ALBEDO = mix(bark, ink * shade, crown);
	ALPHA = tex.a;
	ALPHA_SCISSOR_THRESHOLD = 0.35;
}
