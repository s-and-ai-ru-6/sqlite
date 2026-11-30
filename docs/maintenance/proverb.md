# Proverb complexity study

## Input and supported conclusion

The input is a JSON array of pieces. The exercise contract supports arbitrary
array length, so input size `n` is the number of pieces.

The reference implementation is linear in `n`:

| `n` pieces | Recursive pair rows | Final row | Total output lines |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 |
| 1 | 0 | 1 | 1 |
| `n > 1` | `n - 1` | 1 | `n` |

It performs one recursive step per adjacent pair and one final line. The
result text has `n` lines for `n > 0`, so storing and concatenating that text
also has linear growth.

## Measurements

Correctness is asserted before timing. The check uses valid arrays containing
1, 4, and 7 pieces, with five repeated process executions per size. The report
is a median wall time from starting `sqlite3` to receiving the result.

These times include SQLite process startup and file/input setup; they are not
a claim about isolated SQL engine cost. They also do not claim that one timing
run proves asymptotic behavior. The branch/operation table above describes
algorithm work, while repeated wall-time measurements provide only a bounded
environment observation.

Run:

```sh
python3.12 work/R08-T055/check.py
```
