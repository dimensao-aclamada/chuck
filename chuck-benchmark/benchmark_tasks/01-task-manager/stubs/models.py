from dataclasses import dataclass, field
from datetime import date
from typing import Optional


@dataclass
class Task:
    id: int
    title: str
    project: str
    status: str = "todo"
    due: Optional[date] = None
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "project": self.project,
            "status": self.status,
            "due": self.due.isoformat() if self.due else None,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        due = date.fromisoformat(data["due"]) if data.get("due") else None
        return cls(
            id=data["id"],
            title=data["title"],
            project=data.get("project", "inbox"),
            status=data.get("status", "todo"),
            due=due,
            notes=data.get("notes", ""),
        )
