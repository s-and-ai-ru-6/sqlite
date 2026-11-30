-- MUTANT (R08-T044): drops the rule that a word is not its own anagram.
-- Two words are anagrams when they contain the same letters, ignoring case.
-- So each word gets a "signature": its lowercase letters sorted
-- alphabetically ("Stone" -> "enost"). A candidate is an anagram of the
-- subject when the signatures are equal, unless the two words are the same
-- word, ignoring case: a word is not its own anagram.
DROP TABLE IF EXISTS word_signature;

CREATE TEMPORARY TABLE word_signature AS
SELECT
  CAST(word AS TEXT) word
FROM
  (
    SELECT
      LOWER(subject) word
    FROM
      anagram
    UNION
    SELECT
      LOWER(j.VALUE)
    FROM
      anagram,
      JSON_EACH(candidates) j
  );

ALTER TABLE word_signature
ADD signature TEXT;

UPDATE word_signature
SET
  signature = (
    -- Split the word into single characters, then join the letters back
    -- together in sorted order.
    WITH RECURSIVE
      chars (rest, ch) AS (
        VALUES
          (word, '')
        UNION ALL
        SELECT
          SUBSTR(rest, 2),
          SUBSTR(rest, 1, 1)
        FROM
          chars
        WHERE
          LENGTH(rest) > 0
      )
    SELECT
      GROUP_CONCAT(ch, '')
    FROM
      (
        SELECT
          ch
        FROM
          chars
        WHERE
          UNICODE(ch) BETWEEN UNICODE('a') AND UNICODE('z')
        ORDER BY
          ch
      )
  );

UPDATE anagram
SET
  result = (
    SELECT
      JSON_GROUP_ARRAY(candidate)
    FROM
      (
        SELECT
          subject,
          candidate,
          (
            SELECT
              signature
            FROM
              word_signature
            WHERE
              LOWER(subject) = word
          ) AS subject_signature,
          (
            SELECT
              signature
            FROM
              word_signature
            WHERE
              LOWER(candidate) = word
          ) AS candidate_signature
        FROM
          (
            SELECT
              subject,
              j.VALUE AS candidate
            FROM
              JSON_EACH(candidates) AS j
          )
      )
    WHERE
      subject_signature = candidate_signature
  );
