from dataclasses import dataclass, field
from typing import List


@dataclass
class Contact:
    id: int
    name: str
    email: str = ""
    phone: str = ""
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Contact":
        return cls(
            id=data["id"],
            name=data["name"],
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            tags=data.get("tags", []),
        )
