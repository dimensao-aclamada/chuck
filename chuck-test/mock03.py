# mock03.py
# Simple mock module for testing

import random

def get_random_number(min_val=1, max_val=100):
    """Generate a random number between min_val and max_val."""
    return random.randint(min_val, max_val)

def get_random_choice(choices):
    """Select a random item from a list."""
    return random.choice(choices)

class RandomGenerator:
    def __init__(self, seed=None):
        if seed:
            random.seed(seed)
    
    def generate_list(self, size, min_val=1, max_val=100):
        """Generate a list of random numbers."""
        return [random.randint(min_val, max_val) for _ in range(size)]
