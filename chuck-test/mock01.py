# mock01.py
# Simple mock module for testing

def hello_world():
    """Returns a simple greeting."""
    return "Hello, World!"

def add_numbers(a, b):
    """Add two numbers together."""
    return a + b

class MockClass:
    def __init__(self, value):
        self.value = value
    
    def get_value(self):
        return self.value
    
    def set_value(self, value):
        self.value = value
