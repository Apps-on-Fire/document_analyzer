"""Tests for the FilePromptStore infrastructure adapter."""

import pytest

from src.infrastructure.prompts.file_prompt_store import FilePromptStore


class TestFilePromptStore:
    """Tests for FilePromptStore with temporary files."""

    def test_load_charter_reads_yaml(self, tmp_path):
        """load_charter reads and parses a YAML file correctly."""
        charter_file = tmp_path / "legal_qa_v1.yaml"
        charter_file.write_text(
            "system_prompt_template: 'You are a legal assistant.'\nversion: 1\n"
        )

        store = FilePromptStore(prompts_dir=str(tmp_path))
        charter = store.load_charter("legal_qa_v1")

        assert charter["system_prompt_template"] == "You are a legal assistant."
        assert charter["version"] == 1

    def test_load_charter_missing_file_raises(self, tmp_path):
        """Missing charter file raises FileNotFoundError."""
        store = FilePromptStore(prompts_dir=str(tmp_path))

        with pytest.raises(FileNotFoundError, match="Prompt charter not found"):
            store.load_charter("nonexistent_version")

    def test_get_active_version_default(self, tmp_path):
        """Default active version is legal_qa_v1."""
        store = FilePromptStore(prompts_dir=str(tmp_path))
        assert store.get_active_version() == "legal_qa_v1"

    def test_get_active_version_custom(self, tmp_path):
        """Custom active version is returned."""
        store = FilePromptStore(
            prompts_dir=str(tmp_path),
            active_version="legal_qa_v2",
        )
        assert store.get_active_version() == "legal_qa_v2"

    def test_load_charter_complex_yaml(self, tmp_path):
        """Complex YAML with nested structures is parsed correctly."""
        charter_file = tmp_path / "complex.yaml"
        charter_file.write_text(
            "system_prompt_template: 'Template with {evidence_block}'\n"
            "metadata:\n"
            "  author: test\n"
            "  tags:\n"
            "    - legal\n"
            "    - qa\n"
        )

        store = FilePromptStore(prompts_dir=str(tmp_path))
        charter = store.load_charter("complex")

        assert "evidence_block" in charter["system_prompt_template"]
        assert charter["metadata"]["author"] == "test"
        assert len(charter["metadata"]["tags"]) == 2
