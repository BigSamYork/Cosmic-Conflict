class_name RockBreakup
extends Node3D

var chunks: Array[Node3D] = []
var velocities := PackedVector3Array()
var spins := PackedVector3Array()
var age: float = 0.0
var lifetime: float = 2.0
var solid_material: ShaderMaterial
var polygons: BreakupEffect

func build(rock: Asteroid, shattered: bool) -> void:
	global_position = rock.global_position
	lifetime = 2.0 if shattered else 0.7
	# Keep solid asteroids in the opaque pass. The freshly exposed slabs use
	# the same mineral field on an independent, fading material.
	solid_material = AsteroidArt.material_for(rock.variant, rock.tint(), rock.glacial, rock.composition(), true)
	for i in range(7 if shattered else 2):
		var chunk := AsteroidArt.shard((rock.variant + i) % AsteroidArt.VARIANTS, solid_material)
		var azimuth := i * 2.39996 + rock.phase
		var direction := Vector3(sin(azimuth), cos(i * 1.73), cos(azimuth)).normalized()
		var radius := rock.radius * (0.11 + fmod(0.71 * i + 0.43, 1.0) * 0.10)
		chunk.position = direction * rock.radius * 0.45
		chunk.basis = Basis.looking_at(direction).rotated(direction, azimuth).scaled(Vector3.ONE * radius)
		add_child(chunk)
		chunks.append(chunk)
		velocities.append(direction * (6.3 + fmod(i * 0.616, 1.0) * 6.8))
		spins.append(AsteroidArt.tumble_velocity(11000 + rock.variant * 19 + i) * 5.0)
	polygons = BreakupEffect.new()
	add_child(polygons)
	polygons.orbital = true
	polygons.build(rock, shattered, rock.tint(), 48, lifetime, 8)
	polygons.solid_instances.material_override = solid_material
	polygons.line_instances.material_override = solid_material

func advance(delta: float) -> void:
	age += delta
	var opacity := 1.0 - smoothstep(lifetime * 0.25, lifetime, age)
	solid_material.set_shader_parameter(&"effect_opacity", opacity)
	for i in chunks.size():
		chunks[i].position += velocities[i] * delta
		chunks[i].basis = Basis(spins[i].normalized(), spins[i].length() * delta) * chunks[i].basis
	polygons.advance(delta)

func complete() -> bool:
	return age >= lifetime
