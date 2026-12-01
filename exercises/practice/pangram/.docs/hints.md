# Hints

## Approach Selection

There are two common ways to check whether a sentence contains every letter `a`–`z` in SQLite:

1. **Explicit `INSTR` conjunction**: Normalize the input with `LOWER(sentence)` and chain 26 `INSTR(..., 'a') AND ... AND INSTR(..., 'z')` checks.
   - **Trade-off**: Very fast and easy for SQLite to short-circuit on the first missing letter, with zero extra row generation, at the cost of repeating the `INSTR` call 26 times.
2. **Recursive CTE over character codes**: Generate `UNICODE('a')` through `UNICODE('z')` in a `WITH RECURSIVE` CTE and verify with `NOT EXISTS` that no letter has `INSTR(LOWER(sentence), CHAR(code)) = 0`.
   - **Trade-off**: Avoids 26-way repetition and keeps the alphabet range declarative, at the cost of generating 26 CTE rows per evaluation.

### Worked Example

For `sentence = 'The quick brown fox jumps over the lazy dog'`:
- `LOWER(sentence)` normalizes `'T'` to `'t'`.
- Every letter `'a'`–`'z'` has `INSTR(LOWER(sentence), ch) > 0`, so both approaches evaluate to `1` (`true`).
- For `sentence = 'a quick movement of the enemy will jeopardize five gunboats'`, `'x'` is missing (`INSTR(..., 'x') = 0`), so both approaches evaluate to `0` (`false`).
