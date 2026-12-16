class_name XyloField
extends FrostField

enum Kind { ACID, SPORES }
const ACID_DAMAGE: float = 18.0
var kind: Kind = Kind.ACID

func _ready() -> void:
	if kind == Kind.ACID:
		_install(Deposit.Kind.ACID, XyloArt.acid_plume())
	else:
		_install(Deposit.Kind.SPORES, XyloArt.spore_plume())
