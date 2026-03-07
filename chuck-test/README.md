# chuck-test

A demonstration project for [Chuck](https://chuck.dev), showcasing how Chuck manages AI-assisted coding tasks on a simple Python project.

## What This Project Demonstrates

This project is a mock Python codebase used to show Chuck in action. It contains three utility modules (`mock01`, `mock02`, `mock03`) and a `main.py` entry point that exercises each of them.

| Module | What it shows |
|--------|--------------|
| `mock01.py` | Basic functions and a simple class |
| `mock02.py` | A stateful `Calculator` class with operation history |
| `mock03.py` | Random number generation with optional seeding |

## Running the Demo

```bash
python main.py
```

### Expected Output

```
Chuck Demo — chuck-test project

=== mock01: Basics ===
Hello, World!
add_numbers(3, 4) = 7
MockClass value: 42
MockClass value after set: 99

=== mock02: Calculator ===
multiply(6, 7) = 42
is_even(10) = True
is_even(7) = False
Calculator history:
  10 add 5 = 15
  10 subtract 3 = 7
  4 multiply 5 = 20
  20 divide 4 = 5.0

=== mock03: Random ===
Random number (1-100): <random>
Random choice from ['apple', 'banana', 'cherry']: <random>
Random list (seed=42, size=5): [82, 15, 4, 95, 36]

Done.
```

## Requirements

- Python 3.7+
- No external dependencies

## Project Structure

```
chuck-test/
├── main.py       # Demo entry point
├── mock01.py     # Basic functions and MockClass
├── mock02.py     # Calculator class
├── mock03.py     # Random number utilities
└── README.md
```
