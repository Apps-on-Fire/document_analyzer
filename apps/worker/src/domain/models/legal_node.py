"""Composite pattern tree node for legal document hierarchy."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LegalNode:
    """Composite pattern node representing a legal document hierarchy element.

    Each node corresponds to a structural division of a legal document
    (title, part, subpart, section, etc.) and can contain child nodes
    forming a tree that mirrors the document's logical structure.
    """

    heading_level: str  # HeadingLevel enum value
    title: str
    text: str = ""
    page_start: int = 0
    page_end: int = 0
    section_number: str = ""
    part_number: str = ""
    subpart_label: str = ""
    appendix_label: str = ""
    children: list[LegalNode] = field(default_factory=list)
    parent: LegalNode | None = field(default=None, repr=False)

    def add_child(self, child: LegalNode) -> None:
        """Add a child node and set its parent reference."""
        child.parent = self
        self.children.append(child)

    def full_text(self) -> str:
        """Get concatenated text of this node and all descendants."""
        parts = [self.text] if self.text else []
        for child in self.children:
            parts.append(child.full_text())
        return "\n".join(parts)

    def depth(self) -> int:
        """Return the depth of this node in the tree (root = 0)."""
        d = 0
        node = self.parent
        while node:
            d += 1
            node = node.parent
        return d

    def find_ancestor(self, heading_level: str) -> LegalNode | None:
        """Walk up the tree and return the first ancestor matching the given heading level."""
        node = self.parent
        while node:
            if node.heading_level == heading_level:
                return node
            node = node.parent
        return None
