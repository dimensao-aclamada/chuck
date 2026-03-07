import json
import os
from typing import List

from config import DATA_FILE
from models import Expense


class StorageBackend:
    def __init__(self, path: str = DATA_FILE):
        self.path = path

    def save(self, expenses: List[Expense]) -> None:
        # TODO: serialize expenses to JSON and write to self.path
        raise NotImplementedError

    def load(self) -> List[Expense]:
        # TODO: read self.path and deserialize into a list of Expense objects.
        # Return an empty list if the file does not exist.
        raise NotImplementedError

    def next_id(self, expenses: List[Expense]) -> int:
        return max((e.id for e in expenses), default=0) + 1
