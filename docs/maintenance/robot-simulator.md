# Robot-simulator mutation check

## Contract diagnostic

The smallest existing advancement case is
`f0dc2388-cddc-4f83-9bed-bcf46b8fc7b8`:

- Input: `{"position":{"x":0,"y":0},"direction":"north","instructions":"A"}`
- Expected: `{"position":{"x":0,"y":1},"direction":"north"}`
- Existing test description: `facing north increments Y`

The diagnosis relies on the Exercism contract: coordinates increase toward
north and east. Advancing north changes only `y`, from `0` to `1`.

## Deliberate mutant

In a temporary copy of `.meta/example.sql`, replace:

```sql
('north', 0, 'y', 1)
```

with:

```sql
('north', 0, 'y', 2)
```

This is a semantic mutation: it changes the distance of one advance without
changing SQL formatting or turning formatting differences into behavior.
The mutation is never applied to the maintained reference or learner stub.

## Result

The original reference passes all 18 enabled test entries. The mutant produces
`y = 2` for the north-advance diagnostic, so test
`f0dc2388-cddc-4f83-9bed-bcf46b8fc7b8` rejects it.

## Automated check

Run:

```sh
python3.12 work/R08-T053/check.py
```

The check requires:

1. A complete `output.json` with at least one test entry.
2. Every original-reference entry to have status `pass`.
3. The north-advance row to fail with the temporary mutant.
4. A non-zero task check if any assertion fails.
