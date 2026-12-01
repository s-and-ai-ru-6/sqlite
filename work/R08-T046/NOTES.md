# R08-T046 - Meetup Implementation Comparison

## Objective

Compare two genuinely different SQL implementations
for calculating meetup dates.

## Approach A

The maintained reference uses direct date calculation
with SQLite weekday modifiers.

## Approach B

The alternative generates calendar dates using a
recursive CTE, filters matching weekdays and ranks them.

## Comparison

Approach A avoids enumerating calendar dates.
Approach B generates 28 to 31 intermediate dates
and performs additional filtering and ranking.

Approach B makes calendar selection more explicit.
Approach A is more compact.

No measured performance advantage is claimed.

## Validation

- Approach A: 95/95 canonical tests passed.
- Approach B: 95/95 canonical tests passed.
- Total successful test executions: 190.
- Both approaches agreed on all 95 cases.
- Expected and actual dates matched.
- Original learner solution remained unchanged.
- Automated checker exit code: 0.

## Reproduction

From the repository root:

    python3 work/R08-T046/check.py

Each implementation runs inside a separate temporary
copy of the exercise.

## Evidence

- approach-a.sql
- approach-b.sql
- approach-a-results.json
- approach-b-results.json
- approach-a-cases.json
- approach-b-cases.json
- check.py
- test-results.log
- tool-versions.log

## Conclusion

Both implementations satisfy the same enabled canonical
test cases using different computational approaches.

The learner-facing hints explain their trade-offs
without providing a complete solution.
