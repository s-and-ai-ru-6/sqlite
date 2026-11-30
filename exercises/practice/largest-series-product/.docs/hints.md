# Hints

## How a row is checked

Each test row in `"largest-series-product"` has `digits` (TEXT) and `span` (INTEGER).
Your solution fills in **exactly one** of the other two columns:

- `result`: the largest product, as a number, when the input is valid. Leave `error` as `NULL`.
- `error`: one of three exact messages when the input is invalid. Leave `result` as `NULL`.

A test passes only when both columns match. For example, a correct `result` with a non-`NULL` `error` fails.
`result` is compared as a number, so `18` and `18.0` are both accepted.

## Decision table

These are all the enabled test cases. The rows are grouped by the rule that decides the outcome.

| Condition | Test input (`digits`, `span`) | `result` | `error` |
| --------- | ----------------------------- | -------- | ------- |
| `span < 0` | `'12345'`, `-1` | `NULL` | `span must not be negative` |
| `digits` has a character other than `0`–`9` | `'1234a5'`, `2` | `NULL` | `digits input must only contain digits` |
| `span > LENGTH(digits)` | `'123'`, `4` | `NULL` | `span must not exceed string length` |
| ↳ also with an empty string | `''`, `1` | `NULL` | `span must not exceed string length` |
| `span = 0` (the empty product is 1) | `''`, `0` | `1` | `NULL` |
| ↳ also with a non-empty string | `'123'`, `0` | `1` | `NULL` |
| every series contains a `0` | `'0000'`, `2` | `0` | `NULL` |
| ↳ | `'99099'`, `3` | `0` | `NULL` |
| `span = LENGTH(digits)` (one series) | `'29'`, `2` | `18` | `NULL` |
| otherwise: the maximum over all series of length `span` | `'0123456789'`, `2` | `72` | `NULL` |
| ↳ | `'576802143'`, `2` | `48` | `NULL` |
| ↳ | `'0123456789'`, `3` | `504` | `NULL` |
| ↳ | `'1027839564'`, `3` | `270` | `NULL` |
| ↳ | `'0123456789'`, `5` | `15120` | `NULL` |
| ↳ | 50-digit number, `6` | `23520` | `NULL` |

### Why the error messages read like this

`.meta/tests.toml` turns off three older error cases (`include = false`).
Each one is replaced by a newer case with the same input and a `reimplements` key.
The newer cases come from problem-specifications and carry the messages above.
So "empty string with a non-zero span" uses the *span must not exceed string length* message: an empty string is just a string shorter than the span.

## What the exercise does **not** specify

The tests only ever break one rule at a time. When an input breaks several rules, the exercise leaves the outcome open:

- `digits` contains a non-digit **and** `span` is too long, for example `'1a'`, `5`
- `digits` contains a non-digit **and** `span` is negative, for example `'12a'`, `-1`
- `digits` contains a non-digit **and** `span = 0`, for example `'1a'`, `0`

For these inputs any of the matching messages is acceptable, so you do not need to check the rules in any particular order.
The tests also never use `NULL` values or whitespace in `digits`, so you do not need to handle them.
