UPDATE "pig-latin"
SET
  result = (
    WITH
      words (word) AS (
        SELECT
          j.value
        FROM
          JSON_EACH(PRINTF('["%s"]', REPLACE(phrase, ' ', '","'))) j
      )
    SELECT
      GROUP_CONCAT(word, ' ')
    FROM
      (
        SELECT
          (
            WITH
              -- Rule 2 moves the leading run of consonants, so the only state it
              -- needs is the length of that run. LTRIM with a character set strips
              -- exactly that run; `y` is in the set because a leading `y` is a
              -- consonant (`yellow` -> `ellowyay`). Rules 1, 3 and 4 are tested
              -- first, so this length is only used when none of them applies.
              -- One row per word: the value depends on `word` alone.
              split_word (word, consonant_run) AS (
                SELECT
                  word,
                  LENGTH(word) - LENGTH(LTRIM(word, 'bcdfghjklmnpqrstvwxyz'))
              )
            SELECT
              CASE
                WHEN REGEXP ('^([aeiou]|xr|yt)', word) THEN word || 'ay'
                WHEN REGEXP ('^[bcdfghjklmnpqrstvwxyz]*qu', word) THEN PRINTF(
                  '%s%say',
                  SUBSTR(word, INSTR(word, 'qu') + 2),
                  SUBSTR(word, 1, INSTR(word, 'qu') + 1)
                )
                WHEN REGEXP ('^[bcdfghjklmnpqrstvwxz]+y', word) THEN PRINTF(
                  '%s%say',
                  SUBSTR(word, INSTR(word, 'y')),
                  SUBSTR(word, 1, INSTR(word, 'y') - 1)
                )
                WHEN GLOB('[bcdfghjklmnpqrstvwxyz]*', word) THEN PRINTF(
                  '%s%say',
                  SUBSTR(word, consonant_run + 1),
                  SUBSTR(word, 1, consonant_run)
                )
              END
            FROM
              split_word
          ) AS word
        FROM
          words
      )
  );
