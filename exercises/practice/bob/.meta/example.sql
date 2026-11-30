WITH
  trimmed AS (
    SELECT
      input,
      TRIM(input, CHAR(32, 9, 10, 13)) AS trimmed
    FROM
      bob
  ),
  -- Bob's reply depends on the normalized input, not whitespace that is outside the message.
  classified AS (
    SELECT
      input,
      trimmed = '' AS is_empty_after_trim,
      trimmed LIKE '%?' AS ends_with_question,
      trimmed GLOB '*[a-zA-Z]*'
      AND trimmed = UPPER(trimmed) AS is_yelling
    FROM
      trimmed
  )
UPDATE bob
SET
  reply = CASE
    WHEN classified.is_empty_after_trim THEN 'Fine. Be that way!'
    WHEN classified.is_yelling
    AND classified.ends_with_question THEN 'Calm down, I know what I''m doing!'
    WHEN classified.is_yelling THEN 'Whoa, chill out!'
    WHEN classified.ends_with_question THEN 'Sure.'
    ELSE 'Whatever.'
  END
FROM
  classified
WHERE
  bob.input = classified.input;
