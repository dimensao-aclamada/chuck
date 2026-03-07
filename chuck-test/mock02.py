# mock02.py
# Simple mock module for testing

def multiply(a, b):
    """Multiply two numbers."""
    return a * b

def is_even(number):
    """Check if a number is even."""
    return number % 2 == 0

class Calculator:
    def __init__(self):
        self.history = []
    
    def calculate(self, operation, a, b):
        result = 0
        if operation == "add":
            result = a + b
        elif operation == "subtract":
            result = a - b
        elif operation == "multiply":
            result = a * b
        elif operation == "divide":
            result = a / b if b != 0 else None
        
        self.history.append(f"{a} {operation} {b} = {result}")
        return result
