# Hints

## General

- In JSON, all object keys are strings. In the legacy format, the scores are keys (e.g., `"1"` in `{"1": ["A"]}`), which are extracted as text by JSON traversal functions.
- The new format requires the transformed letters to map to numeric integer scores, not text values (e.g., `{"a": 1}`, not `{"a": "1"}`). Ensure any scores extracted from JSON paths or keys are converted to numbers (for instance, by adding `0` or using `CAST(... AS INTEGER)`).
- Remember that the keys in the output JSON object must be lowercase letters and sorted alphabetically. In SQLite, aggregate functions like `json_group_object()` construct object keys in the order rows are supplied, so ordering rows before grouping ensures the desired key order.

## Diagnostic Test Case

- Consider the minimal input:
  ```json
  {"1": ["A"]}
  ```
  Expected output:
  ```json
  {"a": 1}
  ```
  If your query returns `{"a": "1"}` instead of `{"a": 1}`, check that the extracted score is converted to an integer. If it returns `{"A": 1}`, verify that letters are converted to lowercase.
