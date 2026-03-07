from datetime import date
from typing import List

from models import Expense


def filter_by_category(expenses: List[Expense], category: str) -> List[Expense]:
    # TODO: return only expenses whose category matches the given string
    raise NotImplementedError


def filter_by_date_range(expenses: List[Expense], start: date, end: date) -> List[Expense]:
    # TODO: return expenses where start <= expense.date <= end (inclusive on both ends)
    raise NotImplementedError


def sort_expenses(expenses: List[Expense], key: str = "id") -> List[Expense]:
    # TODO: sort expenses by the given key ("id", "date", "amount", or "category")
    raise NotImplementedError
