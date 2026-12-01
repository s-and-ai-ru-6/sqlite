# Hints

## Contract Walkthrough

In `resistor-color`, each test row provides a `color` (`TEXT`) and expects `result` (`INTEGER`) matching the 0-based resistor band index:

| Input (`color`) | Expected (`result`) | Contract Basis |
| --- | --- | --- |
| `'black'` | `0` | First band in the 10-color sequence |
| `'brown'` | `1` | Second band |
| `'red'` | `2` | Third band |
| `'orange'` | `3` | Fourth band |
| `'yellow'` | `4` | Fifth band |
| `'green'` | `5` | Sixth band |
| `'blue'` | `6` | Seventh band |
| `'violet'` | `7` | Eighth band |
| `'grey'` | `8` | Ninth band |
| `'white'` | `9` | Tenth band |

### Unspecified Behavior

- The exercise specification only defines lowercase valid color names (`black` through `white`). Behavior for unknown color names, mixed-case inputs, or `NULL` is outside the exercise contract and is not tested.
