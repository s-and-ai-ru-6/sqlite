# Hints

## Input-to-output walkthrough

The exercise has no canonical input fields. The test setup creates the
`hello_world` table and reads your SQL solution. The maintained test
`af9ffe10-dc13-42d8-a742-e7bdafac449d` (“Say Hi!”) requires one greeting:

| Condition | Required `greeting` result |
| --- | --- |
| The test setup runs the exercise solution once | `Hello, World!` |

Insert that exact string as a text value into `hello_world.greeting`. Preserve
capitalization, punctuation, and the space after the comma.

## Explicitly unspecified behavior

The exercise contract does not specify extra inputs, duplicate rows, ordering,
case-insensitive matching, whitespace normalization, or coercion. Do not add
extra exception or normalization rules unless a later exercise specification
requires them. The only verified outcome for this exercise is the exact
`Hello, World!` greeting.
