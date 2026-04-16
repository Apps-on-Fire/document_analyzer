"""Tests for nextlex_shared.logging — structured logging utilities."""

import logging

import pytest

from nextlex_shared.logging import configure_logging, get_logger


@pytest.fixture(autouse=True)
def _reset_root_logger():
    """Reset the root logger after each test to avoid side-effects."""
    yield
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(logging.WARNING)


class TestConfigureLogging:
    """Tests for configure_logging."""

    def test_sets_root_level_info(self):
        """Default call sets root logger to INFO."""
        configure_logging()
        root = logging.getLogger()
        assert root.level == logging.INFO

    def test_sets_root_level_debug(self):
        """Explicit DEBUG level is applied."""
        configure_logging("DEBUG")
        root = logging.getLogger()
        assert root.level == logging.DEBUG

    def test_sets_root_level_warning(self):
        """Explicit WARNING level is applied."""
        configure_logging("WARNING")
        root = logging.getLogger()
        assert root.level == logging.WARNING

    def test_case_insensitive(self):
        """Level names are case-insensitive."""
        configure_logging("debug")
        root = logging.getLogger()
        assert root.level == logging.DEBUG

    def test_invalid_level_falls_back_to_info(self):
        """Unknown level string falls back to INFO (getattr default)."""
        configure_logging("NONEXISTENT")
        root = logging.getLogger()
        assert root.level == logging.INFO

    def test_handler_added(self):
        """Exactly one handler is present after configuration."""
        configure_logging()
        root = logging.getLogger()
        assert len(root.handlers) == 1

    def test_handler_is_stream_handler(self):
        """The handler is a StreamHandler."""
        configure_logging()
        root = logging.getLogger()
        assert isinstance(root.handlers[0], logging.StreamHandler)

    def test_handler_level_matches(self):
        """The handler level matches the requested level."""
        configure_logging("WARNING")
        root = logging.getLogger()
        assert root.handlers[0].level == logging.WARNING

    def test_formatter_pattern(self):
        """The handler uses the expected format string."""
        configure_logging()
        handler = logging.getLogger().handlers[0]
        assert "%(asctime)s" in handler.formatter._fmt
        assert "%(levelname)" in handler.formatter._fmt
        assert "%(name)s" in handler.formatter._fmt
        assert "%(message)s" in handler.formatter._fmt

    def test_no_duplicate_handlers_on_repeated_calls(self):
        """Calling configure_logging twice does not duplicate handlers."""
        configure_logging()
        configure_logging()
        root = logging.getLogger()
        assert len(root.handlers) == 1

    def test_second_call_replaces_level(self):
        """A second call updates the level."""
        configure_logging("DEBUG")
        configure_logging("ERROR")
        root = logging.getLogger()
        assert root.level == logging.ERROR
        assert len(root.handlers) == 1


class TestGetLogger:
    """Tests for get_logger."""

    def test_returns_logger(self):
        """Returns a logging.Logger instance."""
        logger = get_logger("test.module")
        assert isinstance(logger, logging.Logger)

    def test_logger_name(self):
        """The returned logger has the requested name."""
        logger = get_logger("nextlex.api")
        assert logger.name == "nextlex.api"

    def test_same_name_returns_same_logger(self):
        """Two calls with the same name return the same logger object."""
        a = get_logger("nextlex.worker")
        b = get_logger("nextlex.worker")
        assert a is b

    def test_different_names_return_different_loggers(self):
        """Different names produce different loggers."""
        a = get_logger("nextlex.a")
        b = get_logger("nextlex.b")
        assert a is not b
