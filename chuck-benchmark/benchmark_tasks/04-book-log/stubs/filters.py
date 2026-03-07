from typing import List

from models import Book


def filter_by_status(books: List[Book], status: str) -> List[Book]:
    # TODO: return only books whose status matches the given string
    raise NotImplementedError


def filter_by_author(books: List[Book], author: str) -> List[Book]:
    # TODO: return books whose author contains the query (case-insensitive, partial match)
    raise NotImplementedError


def sort_books(books: List[Book], key: str = "id") -> List[Book]:
    # TODO: sort by the given key ("id", "title", "author", or "rating").
    # For "rating", books with no rating (rating=None) should sort last.
    raise NotImplementedError
