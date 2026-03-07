from typing import List
from models import Task


STATUS_ICONS = {"todo": "[ ]", "done": "[x]"}


def format_task(task: Task) -> str:
    icon = STATUS_ICONS.get(task.status, "[ ]")
    due_str = f" (due {task.due})" if task.due else ""
    return f"  {icon} #{task.id:03d} {task.title}{due_str}  [{task.project}]"


def format_task_list(tasks: List[Task], header: str = "") -> str:
    if not tasks:
        return "(no tasks)"
    lines = []
    if header:
        lines.append(header)
        lines.append("-" * len(header))
    for task in tasks:
        lines.append(format_task(task))
    return "\n".join(lines)
