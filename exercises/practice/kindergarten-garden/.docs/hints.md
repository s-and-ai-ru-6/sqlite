# Hints

## General

- `diagram` holds both rows in one string, separated by a newline (`char(10)`).
  The first row comes before the newline and the second row after it.
- Each child owns two cups in each row: one pair in the first row and the pair directly below it.
  The pair's position in a row depends only on the child's place in the alphabetical list (Alice first).
- `result` lists the four plants as comma-separated names in this order: first row left, first row right, second row left, second row right.

## If only the big garden passes

The tests use gardens of several widths, from 2 cups per row up to 24.
If your solution passes every "full garden" test but fails "garden with single student", it probably assumes every row is 24 cups wide.

Find where the second row starts from the position of the newline in `diagram`, not from a fixed number.
Try this small input:

| diagram | student | expected result |
| ------- | ------- | --------------- |
| `'RC' \|\| char(10) \|\| 'GG'` | Alice | `radishes,clover,grass,grass` |

If you get only `radishes,clover`, your solution is reading the second row from past the end of the string, and `substr` returns an empty string there.
