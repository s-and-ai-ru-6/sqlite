# Hints

An advance depends on both the robot's facing direction and one direction
table entry. Before changing the position, verify that north advances on the
`y` axis with an increment of `+1`, east advances on `x` with `+1`, and the
south/west counterparts use `-1`.

As a diagnostic input, try a robot at `{0, 0}` facing north with instructions
`A`. The contract requires `{0, 1}` facing north. If it moves a different
distance, review the direction-to-axis and direction-to-increment mapping
before checking the recursive instruction loop.
