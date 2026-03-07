from dataclasses import dataclass
from datetime import date


@dataclass
class Expense:
    id: int
    amount_cents: int  # stored as integer cents to avoid float precision issues
    category: str
    date: date
    description: str = ""

    @property
    def amount(self) -> float:
        return self.amount_cents / 100

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "amount_cents": self.amount_cents,
            "category": self.category,
            "date": self.date.isoformat(),
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Expense":
        return cls(
            id=data["id"],
            amount_cents=data["amount_cents"],
            category=data["category"],
            date=date.fromisoformat(data["date"]),
            description=data.get("description", ""),
        )
