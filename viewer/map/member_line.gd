class_name MemberLine
extends MultiMeshInstance2D
## The thin lines of the members of an opened people, at the feet of figures and buildings: the people's colour
## with a dark edge, under every figure. All are one `MultiMesh`, so hundreds of them are one draw call, also while
## their bodies move. Sizes are in map pixels.

## The coloured part of each shown line.
var lines: Array[Rect2] = []
var color: Color = Color.WHITE


func _init() -> void:
	var quad: QuadMesh = QuadMesh.new()
	quad.size = Vector2.ONE
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_2D
	multimesh.use_colors = true
	multimesh.mesh = quad


## Shows these lines and no other. The edge reaches `edge` past each side.
func show_lines(of: Array[Rect2], in_color: Color, outline: Color, edge: float) -> void:
	lines = of
	color = in_color
	var count: int = lines.size()
	if multimesh.instance_count != 2 * count:
		multimesh.instance_count = 2 * count
	# The edges first, so that no edge lies over a neighbour's colour.
	for index: int in count:
		_set_rect(index, lines[index].grow(edge), outline)
		_set_rect(count + index, lines[index], color)


func _set_rect(instance: int, rect: Rect2, of: Color) -> void:
	multimesh.set_instance_transform_2d(instance,
		Transform2D(Vector2(rect.size.x, 0.0), Vector2(0.0, rect.size.y), rect.get_center()))
	multimesh.set_instance_color(instance, of)
