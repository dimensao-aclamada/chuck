from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class Book:
    id: int
    title: str
    author: str
    status: str = "want"
    rating: Optional[int] = None  # 1-5; None means unrated
    notes: str = ""
    started: Optional[date] = None
    finished: Optional[date] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "status": self.status,
            "rating": self.rating,
            "notes": self.notes,
            "started": self.started.isoformat() if self.started else None,
            "finished": self.finished.isoformat() if self.finished else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Book":
        return cls(
            id=data["id"],
            title=data["title"],
            author=data["author"],
            status=data.get("status", "want"),
            rating=data.get("rating"),
            notes=data.get("notes", ""),
            started=date.fromisoformat(data["started"]) if data.get("started") else None,
            finished=date.fromisoformat(data["finished"]) if data.get("finished") else None,
        )
