from typing import List

from models import Contact


def search_by_name(contacts: List[Contact], query: str) -> List[Contact]:
    # TODO: return contacts whose name contains query (case-insensitive, partial match)
    raise NotImplementedError


def search_by_tag(contacts: List[Contact], tag: str) -> List[Contact]:
    # TODO: return contacts that have the given tag (case-insensitive exact match)
    raise NotImplementedError


def search_any(contacts: List[Contact], query: str) -> List[Contact]:
    # TODO: return contacts where query matches name, email, or any tag (case-insensitive, partial).
    # A contact should appear at most once even if the query matches multiple fields.
    raise NotImplementedError
