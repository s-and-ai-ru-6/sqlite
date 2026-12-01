# Hints

## Approach selection

### Approach 1: Direct date calculation

SQLite date modifiers can calculate the required weekday
from a suitable starting date.

The first occurrence lies between days 1 and 7.
The second lies between days 8 and 14.
The teenth occurrence lies between days 13 and 19.

This approach avoids generating every date in the month.

### Approach 2: Calendar enumeration

A recursive common table expression can generate
the dates within the requested month.

Filter the dates by weekday and rank matching dates
in chronological or reverse chronological order.

This representation makes the calendar logic explicit.

## Worked example

Find the third Tuesday of August 2019.

The Tuesdays are August 6, 13, 20 and 27.

The third matching date is 2019-08-20.

Direct calculation starts from August 15 and advances
to the next Tuesday.

Calendar enumeration selects the third Tuesday.

Both approaches produce the same result.

## Trade-offs

Direct date calculation is compact and requires fewer
intermediate rows.

Calendar enumeration is easier to inspect and extend,
but generates 28 to 31 dates and requires filtering
and ranking.

The last occurrence must account for varying month lengths
and leap years.

Remember that SQLite weekday numbering starts at
Sunday as 0 and ends at Saturday as 6.

## SQLite documentation

https://www.sqlite.org/lang_datefunc.html

https://www.sqlite.org/lang_with.html

https://www.sqlite.org/windowfunctions.html
