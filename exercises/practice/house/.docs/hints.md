# Hints

## General

- Each verse is the previous verse with one more "that …" clause in front of it. Store the twelve clauses once, as rows, instead of typing out twelve verses.
- A test row asks for a range of verses (`start_verse` to `end_verse`), joined with a newline (`CHAR(10)`).

## SQLite: row order is not guaranteed unless you ask for it

This exercise builds text by gluing rows together twice: the clauses inside a verse, and the verses inside a result. Both times, the order of the rows decides the order of the words.
In SQL, a table and the input to an aggregate are unordered sets of rows. [`GROUP_CONCAT`][group-concat] joins its rows in whatever order SQLite happens to visit them, unless you give it an `ORDER BY`.

Without `ORDER BY`, SQLite here visits the rows in the order they were inserted, which is not the order the rhyme needs:

```sql
CREATE TABLE lines (idx INTEGER, line TEXT);
INSERT INTO lines VALUES (2, 'the malt'), (1, 'the house');
SELECT GROUP_CONCAT(line, ' / ') FROM lines;
```

```text
the malt / the house
```

With an `ORDER BY` inside the aggregate (SQLite 3.44 or later), the result no longer depends on how the rows were stored:

```sql
CREATE TABLE lines (idx INTEGER, line TEXT);
INSERT INTO lines VALUES (2, 'the malt'), (1, 'the house');
SELECT GROUP_CONCAT(line, ' / ' ORDER BY idx) FROM lines;
```

```text
the house / the malt
```

Why this matters for `house`:

- The same rows give different strings, and only one of them is the right verse. A query that passes today may fail after an unrelated change, such as a different insert order, an index, or a newer SQLite version, because the first query never stated an order.
- When you use `GROUP_CONCAT` as a window function (`GROUP_CONCAT(…) OVER (ORDER BY idx …)`), the window's `ORDER BY` and frame decide which clauses each verse gets and in which order. This is a convenient way to build each verse from "its clause and every clause after it".
- When you then join verses `start_verse` to `end_verse`, say `ORDER BY` your verse number again. An `ORDER BY` used earlier, while filling a table, is not a promise about how a later query reads that table.

[group-concat]: https://sqlite.org/lang_aggfunc.html#group_concat
