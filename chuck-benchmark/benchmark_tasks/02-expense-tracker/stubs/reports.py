from typing import Dict, List

from models import Expense


def total_by_category(expenses: List[Expense]) -> Dict[str, float]:
    # TODO: return a dict mapping each category name to its total in dollars (float).
    # Only include categories that have at least one expense.
    raise NotImplementedError


def grand_total(expenses: List[Expense]) -> float:
    # TODO: return the sum of all expense amounts in dollars (float)
    raise NotImplementedError
