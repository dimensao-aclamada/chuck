from typing import List, Optional
from models import Task


def filter_by_status(tasks: List[Task], status: str) -> List[Task]:
    # TODO: return only tasks whose status matches the given string
    raise NotImplementedError


def filter_by_project(tasks: List[Task], project: str) -> List[Task]:
    # TODO: return only tasks belonging to the given project
    raise NotImplementedError


def sort_tasks(tasks: List[Task], key: str = "id") -> List[Task]:
    # TODO: sort tasks by the given key ("id", "due", or "project").
    # For "due", tasks with no due date should sort last.
    raise NotImplementedError
