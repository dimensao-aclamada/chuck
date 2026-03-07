import json
import os
from typing import List
from models import Task
from config import DATA_FILE


class StorageBackend:
    def __init__(self, path: str = DATA_FILE):
        self.path = path

    def save(self, tasks: List[Task]) -> None:
        # TODO: serialize tasks to JSON and write to self.path
        raise NotImplementedError

    def load(self) -> List[Task]:
        # TODO: read self.path and deserialize into a list of Task objects.
        # Return an empty list if the file does not exist.
        raise NotImplementedError

    def next_id(self, tasks: List[Task]) -> int:
        return max((t.id for t in tasks), default=0) + 1
