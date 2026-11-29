# Maintenance: Line-up (exercises/practice/line-up)

## Task Information
- **Task ID:** R08-T025
- **Student:** Sudhanshu Khetan (2601010435)
- **Task Type:** Reference complexity study

## Complexity Analysis
The reference implementation updates each row of the `"line-up"` table:

```sql
UPDATE "line-up"
SET
  result = PRINTF(
    '%s, you are the %s customer we serve today. Thank you!',
    name,
    CASE
      WHEN number % 10 = 1
      AND number % 100 != 11 THEN number || 'st'
      WHEN number % 10 = 2
      AND number % 100 != 12 THEN number || 'nd'
      WHEN number % 10 = 3
      AND number % 100 != 13 THEN number || 'rd'
      ELSE number || 'th'
    END
  );
```

### Operation Breakdown Per Row
For each row `(name, number)`:
1. **Branch Evaluation:** Evaluates integer modulo operations (`number % 10`, `number % 100`). At most 3 branches are evaluated before matching or falling into `ELSE`.
2. **String Concatenation:** Appends suffix (`'st'`, `'nd'`, `'rd'`, `'th'`) in constant time $O(1)$.
3. **Template Formatting:** `PRINTF` formats the string template with the customer name and ordinal string in $O(\text{len}(name) + \text{len}(number)) = O(1)$ bounded time.
4. **Row Write:** In-place column update on `"line-up"`.

### Asymptotic Scaling
- **Time Complexity:** $O(N)$ linear time where $N$ is the number of rows (customer records) in the `"line-up"` table.
- **Auxiliary Space:** $O(1)$ extra space beyond storing the input/output table data.

## Empirical Measurement
We benchmark the algorithmic query cost across three canonical input sizes from the exercise domain:
- **Small ($N = 1$ row):** 1 customer record (`Gianna`, 4)
- **Medium ($N = 10$ rows):** 10 customer records (first 10 records from `data.csv`, testing 1-10)
- **Full ($N = 25$ rows):** All 25 canonical test records from `data.csv` (testing up to number 972)

### Timing Methodology
- Correctness is asserted before timing.
- 5 repetitions are measured per input size using high-resolution timers, reporting the median.
- Process startup time (launching `sqlite3` CLI) is distinguished and separated from algorithm execution time (query execution inside SQLite).

### Conclusion and Limits
Because the per-row formatting operation is strictly $O(1)$ arithmetic and string construction, total query runtime scales strictly linearly with the number of customer records $N$. For datasets within typical SQLite table sizes, execution completes in sub-millisecond durations dominated by table I/O.
