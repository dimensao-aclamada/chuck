"""
main.py — Chuck demo entry point

Exercises all three mock modules to show Chuck managing a real Python project.
"""

from mock01 import hello_world, add_numbers, MockClass
from mock02 import multiply, is_even, Calculator
from mock03 import get_random_number, get_random_choice, RandomGenerator


def main():
    print("Chuck Demo — chuck-test project\n")

    # --- mock01: basics ---
    print("=== mock01: Basics ===")
    print(hello_world())
    print(f"add_numbers(3, 4) = {add_numbers(3, 4)}")
    obj = MockClass(42)
    print(f"MockClass value: {obj.get_value()}")
    obj.set_value(99)
    print(f"MockClass value after set: {obj.get_value()}")

    # --- mock02: calculator ---
    print("\n=== mock02: Calculator ===")
    print(f"multiply(6, 7) = {multiply(6, 7)}")
    print(f"is_even(10) = {is_even(10)}")
    print(f"is_even(7) = {is_even(7)}")
    calc = Calculator()
    calc.calculate("add", 10, 5)
    calc.calculate("subtract", 10, 3)
    calc.calculate("multiply", 4, 5)
    calc.calculate("divide", 20, 4)
    print("Calculator history:")
    for entry in calc.history:
        print(f"  {entry}")

    # --- mock03: random ---
    print("\n=== mock03: Random ===")
    print(f"Random number (1-100): {get_random_number()}")
    print(f"Random choice from ['apple', 'banana', 'cherry']: "
          f"{get_random_choice(['apple', 'banana', 'cherry'])}")
    rng = RandomGenerator(seed=42)
    print(f"Random list (seed=42, size=5): {rng.generate_list(5)}")

    print("\nDone.")


if __name__ == "__main__":
    main()
