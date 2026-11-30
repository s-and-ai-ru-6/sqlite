# Hints

## SQLite Representation

- Your solution updates the `"rna-transcription"` table (note the double quotes because the table name contains a hyphen):
  ```sql
  CREATE TABLE "rna-transcription" ("dna" TEXT, "result" TEXT);
  ```
- Each row starts with `dna` populated from `data.csv` and `result` empty (`""`).
- Update `result` for every row so that `(dna, result)` matches `(tests.dna, tests.expected)`.
- There is no `error` column and no row-ordering requirement across rows in the table; each row is evaluated independently by matching `dna` and `result`.

## Input/Output Walkthrough

Each DNA nucleotide maps to its RNA complement **position-by-position**, preserving the original character order from left to right:

- `""` -> `""` (*Empty RNA sequence*): An empty DNA strand has no nucleotides to transcribe, so its RNA complement is also the empty string `""`.
- `"C"` -> `"G"` (*RNA complement of cytosine is guanine*): Single cytosine maps to guanine.
- `"G"` -> `"C"` (*RNA complement of guanine is cytosine*): Single guanine maps to cytosine.
- `"T"` -> `"A"` (*RNA complement of thymine is adenine*): Single thymine maps to adenine.
- `"A"` -> `"U"` (*RNA complement of adenine is uracil*): Single adenine maps to uracil.
- `"ACGTGGTCTTAA"` -> `"UGCACCAGAAUU"` (*RNA complement*): Multi-nucleotide strands are transcribed character-by-character in place (`A`->`U`, `C`->`G`, `G`->`C`, `T`->`A`, ...), preserving the exact sequence order without sorting, reversing, or deduplicating.

> **SQLite `REPLACE()` pitfall:** Because `C` maps to `G` and `G` maps to `C` (and `A` maps to `U` while `T` maps to `A`), chaining `REPLACE()` naively will overwrite already-transcribed characters. Perform replacements in a safe order (for example, `A -> U` before `T -> A`, and using a temporary placeholder like `C -> Z`, `G -> C`, `Z -> G`).

## Decision Table

| Input (`dna`) | Exact Condition | Required `result` | Rationale from Specification |
| :--- | :--- | :--- | :--- |
| `""` | Empty string (`LENGTH(dna) = 0`) | `""` | No nucleotides present to replace |
| `"C"` | Cytosine nucleotide | `"G"` | `C` -> `G` |
| `"G"` | Guanine nucleotide | `"C"` | `G` -> `C` |
| `"T"` | Thymine nucleotide | `"A"` | `T` -> `A` |
| `"A"` | Adenine nucleotide | `"U"` | `A` -> `U` |
| `"ACGTGGTCTTAA"` | Multi-character string of `A`, `C`, `G`, `T` | `"UGCACCAGAAUU"` | Position-by-position complementation preserving order |

## Unspecified Behavior (Outside the Exercise Contract)

The specification and test suite only define behavior for `""` and uppercase DNA strands composed of `A`, `C`, `G`, and `T`. The exercise leaves the following **unspecified**:

- Non-DNA characters (such as `U`, `X`, digits, or punctuation)
- Lowercase letters or whitespace
- `NULL` values in `dna`
- Error reporting or exception raising (there is no `error` column or invalid-input test case)

Do not impose extra exception rules, input coercion, or character-sorting requirements that are not required by the specification.
