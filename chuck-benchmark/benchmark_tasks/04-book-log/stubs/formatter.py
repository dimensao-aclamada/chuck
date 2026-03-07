from typing import List

from models import Book

STATUS_ICONS = {"want": "[ ]", "reading": "[~]", "done": "[x]"}


def format_book(book: Book) -> str:
    icon = STATUS_ICONS.get(book.status, "[ ]")
    rating_str = ""
    if book.rating is not None:
        rating_str = f" [{'*' * book.rating}{'-' * (5 - book.rating)}]"
    dates = ""
    if book.started:
        dates = f" (started {book.started})"
    if book.finished:
        dates = f" (finished {book.finished})"
    return f"  {icon} #{book.id:03d} {book.title} — {book.author}{rating_str}{dates}"


def format_book_list(books: List[Book], header: str = "") -> str:
    if not books:
        return "(no books)"
    lines = []
    if header:
        lines.append(header)
        lines.append("-" * len(header))
    for book in books:
        lines.append(format_book(book))
    return "\n".join(lines)
