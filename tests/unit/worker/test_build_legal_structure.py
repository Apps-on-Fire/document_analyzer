"""Tests for the build_legal_structure service."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from src.application.services.build_legal_structure import build_legal_structure
from src.domain.models.legal_node import LegalNode
from src.domain.ports.text_extractor import PageBlock
from src.infrastructure.parsing.heading_rules import HeadingLevel


class TestBuildLegalStructure:
    """Tests for build_legal_structure delegation."""

    @patch("src.application.services.build_legal_structure.parse")
    def test_delegates_to_parser(self, mock_parse):
        """Calls parse() and returns its result."""
        fake_root = LegalNode(heading_level=HeadingLevel.ROOT, title="root")
        mock_parse.return_value = fake_root

        pages = [PageBlock(page_number=1, text="Some text.")]
        result = build_legal_structure(pages, "doc-1")

        assert result is fake_root
        mock_parse.assert_called_once_with(pages, "doc-1")
