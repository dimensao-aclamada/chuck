from typing import Dict, List

from models import Expense


def format_expense(expense: Expense) -> str:
    return (
        f"  #{expense.id:03d} {expense.date}  {expense.category:10s}"
        f"  ${expense.amount:8.2f}  {expense.description}"
    )


def format_expense_list(expenses: List[Expense], header: str = "") -> str:
    if not expenses:
        return "(no expenses)"
    lines = []
    if header:
        lines.append(header)
        lines.append("-" * len(header))
    for e in expenses:
        lines.append(format_expense(e))
    return "\n".join(lines)


def format_summary(totals: Dict[str, float]) -> str:
    if not totals:
        return "(no expenses)"
    lines = ["Category Summary", "----------------"]
    for cat, total in sorted(totals.items()):
        lines.append(f"  {cat:12s}  ${total:8.2f}")
    grand = sum(totals.values())
    lines.append("  " + "-" * 24)
    lines.append(f"  {'TOTAL':12s}  ${grand:8.2f}")
    return "\n".join(lines)
