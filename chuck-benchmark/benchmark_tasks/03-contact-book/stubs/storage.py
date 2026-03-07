import json
import os
from typing import List

from config import DATA_FILE
from models import Contact


class StorageBackend:
    def __init__(self, path: str = DATA_FILE):
        self.path = path

    def save(self, contacts: List[Contact]) -> None:
        # TODO: serialize contacts to JSON and write to self.path
        raise NotImplementedError

    def load(self) -> List[Contact]:
        # TODO: read self.path and deserialize into a list of Contact objects.
        # Return an empty list if the file does not exist.
        raise NotImplementedError

    def next_id(self, contacts: List[Contact]) -> int:
        return max((c.id for c in contacts), default=0) + 1
