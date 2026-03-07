from typing import List

from models import Contact


def format_contact(contact: Contact) -> str:
    lines = [f"  #{contact.id:03d} {contact.name}"]
    if contact.email:
        lines.append(f"        email: {contact.email}")
    if contact.phone:
        lines.append(f"        phone: {contact.phone}")
    if contact.tags:
        lines.append(f"        tags:  {', '.join(contact.tags)}")
    return "\n".join(lines)


def format_contact_list(contacts: List[Contact], header: str = "") -> str:
    if not contacts:
        return "(no contacts)"
    lines = []
    if header:
        lines.append(header)
        lines.append("-" * len(header))
    for c in contacts:
        lines.append(format_contact(c))
        lines.append("")
    return "\n".join(lines).rstrip()
