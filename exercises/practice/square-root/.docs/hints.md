# Hints

## General

- The result for each row only depends on that row's `radicand`. A scalar subquery inside `UPDATE … SET result = (…)` can see the current row's `radicand`.
- SQLite has no loop statement. To repeat a step until it is done, use a [recursive common table expression][recursive-cte]: one row per iteration, with a `WHERE` clause on the recursive part to stop.
- `/` between two integers is integer division in SQLite (`7 / 2` is `3`), which is what an integer square root needs.

## Choosing an approach

Both approaches below keep a small amount of state per iteration in the CTE's columns. They differ in what that state means.

### Successive approximation (Newton / Heron)

- **State:** one current guess `x`.
- **Step:** replace `x` with the average of `x` and `radicand / x`. Stop when `x * x` equals the radicand.
- **Starting guess:** the radicand itself is always too large, and that is fine. While the guess is far too large, each step roughly halves it. Once the guess is close, each step about doubles the number of correct digits.

### Binary search

- **State:** two bounds `lo` and `hi` that always contain the root.
- **Step:** square the midpoint. If the square is too small, the root lies above the midpoint; otherwise it lies at or below it. Keep the half that still contains the root, and stop when `lo = hi`.
- **No division by the guess:** the step only uses multiplication and comparison. It is easy to reason about, because the interval shrinks by half every time.

### Worked example: radicand 196

The value after each iteration (one CTE row per value):

```text
newton 196: 196 -> 98 -> 50 -> 26 -> 16 -> 14
binary 196: [1,196] -> [1,98] -> [1,49] -> [1,25] -> [14,25] -> [14,19] -> [14,16] -> [14,15] -> [14,14]
```

Newton's first steps only halve the oversized guess. Once the guess gets close, it reaches 14 quickly.
Binary search always halves, so it needs about `log2(radicand)` rows.

### Trade-off

Here is how many rows the recursive CTE produces for each approach:

| radicand | newton rows | binary rows |
| ---: | ---: | ---: |
| 196 | 6 | 9 |
| 65025 | 11 | 16 |
| 1000000 | 13 | 21 |
| 1000000000000 | 24 | 41 |

- **Pick Newton** when you want the fewest iterations. Each row stores one number, but its stopping rule `x * x = radicand` only holds for perfect squares. For `8`, the guesses go `8 -> 4 -> 3 -> 2 -> 3 -> 2 -> …` and never stop. That is safe here only because every input in this exercise is a perfect square.
- **Pick binary search** when you want the loop to end for every input, because `lo < hi` always shrinks. It costs up to about twice as many rows here, and two columns per row. Each step is also a little more work, because the midpoint is squared on both branches.
- Both approaches square numbers as large as about `radicand / 2`. For large radicands, that product overflows a 64-bit integer, and SQLite silently switches to floating point. To keep the comparison exact, compare `mid` with `radicand / mid` instead of squaring.

[recursive-cte]: https://sqlite.org/lang_with.html#recursive_common_table_expressions
