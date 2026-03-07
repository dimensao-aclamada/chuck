import json
import os
from typing import List

from config import DATA_FILE
from models import Book


class StorageBackend:
    def __init__(self, path: str = DATA_FILE):
        self.path = path

    def save(self, books: List[Book]) -> None:
        # TODO: serialize books to JSON and write to self.path
        raise NotImplementedError

    def load(self) -> List[Book]:
        # TODO: read self.path and deserialize into a list of Book objects.
        # Return an empty list if the file does not exist.
        raise NotImplementedError

    def next_id(self, books: List[Book]) -> int:
        return max((b.id for b in books), default=0) + 1
