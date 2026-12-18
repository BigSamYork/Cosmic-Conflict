extends RefCounted
## Rest-pose measurements in the costume elevation. Shared between the
## offline model builder, the rig controls and the seating plan.
const CENTRES := [243, 726, 1240, 1781]
const PX := 880.
# Each row marks the actor's right eye, left eye and mouth, or the helmet slit.
const FACES := [
	[Vector2(261,200), Vector2(315,212), Vector2(288,252)],
	[Vector2(757,246), Vector2(790,255), Vector2(774,251)],
	[Vector2(1260,279), Vector2(1310,295), Vector2(1272,346)],
	[Vector2(1778,218), Vector2(1833,231), Vector2(1804,276)]
]
