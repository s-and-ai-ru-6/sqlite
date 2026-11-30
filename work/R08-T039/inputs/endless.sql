-- Never finishes: used to test timeout and Ctrl-C cleanup.
WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM r)
SELECT count(*) FROM r;
