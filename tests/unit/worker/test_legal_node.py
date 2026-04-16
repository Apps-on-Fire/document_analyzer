"""Tests for LegalNode composite tree."""

from __future__ import annotations

from src.domain.models.legal_node import LegalNode
from src.infrastructure.parsing.heading_rules import HeadingLevel


class TestAddChild:
    """Tests for LegalNode.add_child."""

    def test_add_child_sets_parent(self):
        parent = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        child = LegalNode(heading_level=HeadingLevel.PART, title="part")
        parent.add_child(child)
        assert child.parent is parent

    def test_add_child_appends_to_children(self):
        parent = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        c1 = LegalNode(heading_level=HeadingLevel.PART, title="p1")
        c2 = LegalNode(heading_level=HeadingLevel.PART, title="p2")
        parent.add_child(c1)
        parent.add_child(c2)
        assert parent.children == [c1, c2]

    def test_add_child_overwrites_previous_parent(self):
        old_parent = LegalNode(heading_level=HeadingLevel.ROOT, title="old")
        new_parent = LegalNode(heading_level=HeadingLevel.ROOT, title="new")
        child = LegalNode(heading_level=HeadingLevel.PART, title="child")
        old_parent.add_child(child)
        new_parent.add_child(child)
        assert child.parent is new_parent


class TestFullText:
    """Tests for LegalNode.full_text."""

    def test_leaf_with_text(self):
        node = LegalNode(
            heading_level=HeadingLevel.SECTION, title="sec", text="body text"
        )
        assert node.full_text() == "body text"

    def test_leaf_without_text(self):
        node = LegalNode(heading_level=HeadingLevel.SECTION, title="sec", text="")
        assert node.full_text() == ""

    def test_recursive_concatenation(self, sample_legal_tree):
        root = sample_legal_tree
        part = root.children[0]
        full = part.full_text()
        assert "As used in this chapter." in full
        assert "This part applies." in full

    def test_root_full_text_includes_all(self, sample_legal_tree):
        full = sample_legal_tree.full_text()
        assert "As used in this chapter." in full
        assert "This part applies." in full

    def test_nested_three_levels(self):
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="r", text="root text")
        mid = LegalNode(heading_level=HeadingLevel.PART, title="m", text="mid text")
        leaf = LegalNode(
            heading_level=HeadingLevel.SECTION, title="l", text="leaf text"
        )
        root.add_child(mid)
        mid.add_child(leaf)
        assert root.full_text() == "root text\nmid text\nleaf text"


class TestDepth:
    """Tests for LegalNode.depth."""

    def test_root_depth_is_zero(self):
        root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        assert root.depth() == 0

    def test_child_depth_is_one(self, sample_legal_tree):
        part = sample_legal_tree.children[0]
        assert part.depth() == 1

    def test_grandchild_depth_is_two(self, sample_legal_tree):
        section = sample_legal_tree.children[0].children[0]
        assert section.depth() == 2


class TestFindAncestor:
    """Tests for LegalNode.find_ancestor."""

    def test_finds_matching_ancestor(self, sample_legal_tree):
        section = sample_legal_tree.children[0].children[0]
        ancestor = section.find_ancestor(HeadingLevel.PART)
        assert ancestor is not None
        assert ancestor.heading_level == HeadingLevel.PART

    def test_returns_none_when_no_match(self, sample_legal_tree):
        section = sample_legal_tree.children[0].children[0]
        result = section.find_ancestor(HeadingLevel.APPENDIX)
        assert result is None

    def test_returns_none_for_root(self, sample_legal_tree):
        result = sample_legal_tree.find_ancestor(HeadingLevel.ROOT)
        assert result is None

    def test_finds_root_from_grandchild(self, sample_legal_tree):
        section = sample_legal_tree.children[0].children[0]
        result = section.find_ancestor(HeadingLevel.ROOT)
        assert result is sample_legal_tree

    def test_no_parent_returns_none(self):
        node = LegalNode(heading_level=HeadingLevel.SECTION, title="orphan")
        assert node.find_ancestor(HeadingLevel.ROOT) is None
