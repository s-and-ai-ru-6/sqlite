UPDATE meetup
SET result = (
    WITH RECURSIVE calendar(day) AS (
        SELECT date(printf('%04d-%02d-01', meetup.year, meetup.month))
        UNION ALL
        SELECT date(day, '+1 day')
        FROM calendar
        WHERE day < date(
            printf('%04d-%02d-01', meetup.year, meetup.month),
            '+1 month', '-1 day'
        )
    ),
    matching AS (
        SELECT day
        FROM calendar
        WHERE CAST(strftime('%w', day) AS INTEGER) =
            CASE meetup.dayofweek
                WHEN 'Sunday' THEN 0
                WHEN 'Monday' THEN 1
                WHEN 'Tuesday' THEN 2
                WHEN 'Wednesday' THEN 3
                WHEN 'Thursday' THEN 4
                WHEN 'Friday' THEN 5
                WHEN 'Saturday' THEN 6
            END
    ),
    ranked AS (
        SELECT
            day,
            ROW_NUMBER() OVER (ORDER BY day) AS forward_rank,
            ROW_NUMBER() OVER (ORDER BY day DESC) AS reverse_rank
        FROM matching
    )
    SELECT day
    FROM ranked
    WHERE CASE meetup.week
        WHEN 'first' THEN forward_rank = 1
        WHEN 'second' THEN forward_rank = 2
        WHEN 'third' THEN forward_rank = 3
        WHEN 'fourth' THEN forward_rank = 4
        WHEN 'last' THEN reverse_rank = 1
        WHEN 'teenth' THEN
            CAST(strftime('%d', day) AS INTEGER) BETWEEN 13 AND 19
        ELSE 0
    END
);
