"""Tests for the worker entry point (worker.py)."""

from __future__ import annotations

import argparse
from unittest.mock import MagicMock, patch

import pytest

from src.worker import _build_arg_parser, _process_queue_message, main


class TestBuildArgParser:
    """Tests for _build_arg_parser."""

    def test_valid_ingest_args(self):
        """Ingest subcommand parses pdf_path and required flags."""
        parser = _build_arg_parser()
        args = parser.parse_args(
            ["ingest", "/tmp/test.pdf", "--title-year", "2024", "--title-number", "1"]
        )
        assert args.command == "ingest"
        assert args.pdf_path == "/tmp/test.pdf"
        assert args.title_year == 2024
        assert args.title_number == 1

    def test_valid_listen_args(self):
        """Listen subcommand parses without extra arguments."""
        parser = _build_arg_parser()
        args = parser.parse_args(["listen"])
        assert args.command == "listen"

    def test_missing_required_args(self):
        """Missing required arguments cause SystemExit."""
        parser = _build_arg_parser()
        with pytest.raises(SystemExit):
            parser.parse_args(["ingest", "/tmp/test.pdf"])

    def test_no_subcommand(self):
        """No subcommand causes SystemExit."""
        parser = _build_arg_parser()
        with pytest.raises(SystemExit):
            parser.parse_args([])


class TestProcessQueueMessage:
    """Tests for _process_queue_message."""

    @patch("src.worker.ingest_pdf")
    @patch("src.worker._build_chunk_index")
    @patch("src.worker._build_embedder")
    def test_processes_message(self, mock_embedder, mock_index, mock_ingest):
        """JSON message is parsed and ingest_pdf is called."""
        import json

        message = json.dumps(
            {
                "pdf_path": "/tmp/test.pdf",
                "title_year": 2024,
                "title_number": 1,
                "document_id": "doc-1",
            }
        )
        _process_queue_message(message)
        mock_ingest.assert_called_once()
        call_kwargs = mock_ingest.call_args
        assert (
            call_kwargs.kwargs.get("pdf_path")
            or call_kwargs[1].get("pdf_path") == "/tmp/test.pdf"
        )


class TestBuildEmbedder:
    """Tests for _build_embedder."""

    @patch.dict(
        "os.environ", {"OPENAI_API_KEY": "sk-test", "EMBEDDING_MODEL": "ada-002"}
    )
    @patch("src.worker.OpenAIEmbedder")
    def test_uses_env_vars(self, mock_cls):
        """Reads API key and model from environment."""
        from src.worker import _build_embedder

        _build_embedder()
        mock_cls.assert_called_once_with(api_key="sk-test", embedding_model="ada-002")

    @patch.dict("os.environ", {}, clear=True)
    @patch("src.worker.OpenAIEmbedder")
    def test_defaults_when_env_missing(self, mock_cls):
        """Falls back to defaults when env vars are not set."""
        from src.worker import _build_embedder

        _build_embedder()
        mock_cls.assert_called_once_with(
            api_key="", embedding_model="text-embedding-3-small"
        )


class TestBuildChunkIndex:
    """Tests for _build_chunk_index."""

    @patch.dict(
        "os.environ", {"ELASTICSEARCH_HOSTS": "http://es1:9200,http://es2:9200"}
    )
    @patch("src.worker.ElasticsearchChunkIndex")
    def test_splits_hosts(self, mock_cls):
        """Comma-separated hosts are split into a list."""
        from src.worker import _build_chunk_index

        _build_chunk_index()
        mock_cls.assert_called_once_with(hosts=["http://es1:9200", "http://es2:9200"])

    @patch.dict("os.environ", {}, clear=True)
    @patch("src.worker.ElasticsearchChunkIndex")
    def test_defaults(self, mock_cls):
        """Default host is used when env var is missing."""
        from src.worker import _build_chunk_index

        _build_chunk_index()
        mock_cls.assert_called_once_with(hosts=["http://localhost:9200"])


class TestRunIngest:
    """Tests for _run_ingest."""

    @patch("src.worker.ingest_pdf")
    @patch("src.worker._build_chunk_index")
    @patch("src.worker._build_embedder")
    def test_calls_ingest_pdf(self, mock_embed, mock_idx, mock_ingest):
        """_run_ingest builds deps and calls ingest_pdf with CLI args."""
        from src.worker import _run_ingest

        args = argparse.Namespace(
            pdf_path="/tmp/test.pdf",
            title_year=2025,
            title_number=1,
        )
        _run_ingest(args)
        mock_ingest.assert_called_once()
        kwargs = mock_ingest.call_args[1]
        assert kwargs["pdf_path"] == "/tmp/test.pdf"
        assert kwargs["title_year"] == 2025
        assert kwargs["title_number"] == 1


class TestRunListen:
    """Tests for _run_listen."""

    @patch("src.worker._process_queue_message")
    @patch("src.worker.redis")
    def test_processes_one_message_then_stops(self, mock_redis_mod, mock_process):
        """Consumes one message from Redis queue."""
        from src.worker import _run_listen

        mock_client = MagicMock()
        mock_redis_mod.from_url.return_value = mock_client
        # Simulate one message then KeyboardInterrupt to exit the loop
        mock_client.blpop.side_effect = [
            (
                b"queue",
                b'{"pdf_path": "/tmp/t.pdf", "title_year": 2025, "title_number": 1}',
            ),
            KeyboardInterrupt,
        ]
        with pytest.raises(KeyboardInterrupt):
            _run_listen()
        mock_process.assert_called_once()

    @patch("src.worker._process_queue_message")
    @patch("src.worker.redis")
    def test_handles_none_result(self, mock_redis_mod, mock_process):
        """None from blpop (timeout) causes continue."""
        from src.worker import _run_listen

        mock_client = MagicMock()
        mock_redis_mod.from_url.return_value = mock_client
        mock_client.blpop.side_effect = [None, KeyboardInterrupt]
        with pytest.raises(KeyboardInterrupt):
            _run_listen()
        mock_process.assert_not_called()

    @patch("src.worker._process_queue_message", side_effect=ValueError("bad"))
    @patch("src.worker.redis")
    def test_handles_job_failure(self, mock_redis_mod, mock_process):
        """Job failure is caught and logged."""
        from src.worker import _run_listen

        mock_client = MagicMock()
        mock_redis_mod.from_url.return_value = mock_client
        mock_client.blpop.side_effect = [
            (
                b"queue",
                b'{"pdf_path": "/tmp/t.pdf", "title_year": 2025, "title_number": 1}',
            ),
            KeyboardInterrupt,
        ]
        with pytest.raises(KeyboardInterrupt):
            _run_listen()


class TestMain:
    """Tests for the main entry point."""

    @patch("src.worker._run_ingest")
    @patch("src.worker._build_arg_parser")
    def test_ingest_command(self, mock_parser_fn, mock_run_ingest):
        """Ingest command dispatches to _run_ingest."""
        mock_parser = MagicMock()
        mock_parser_fn.return_value = mock_parser
        mock_args = argparse.Namespace(command="ingest")
        mock_parser.parse_args.return_value = mock_args

        result = main()
        assert result == 0
        mock_run_ingest.assert_called_once_with(mock_args)

    @patch("src.worker._run_listen")
    @patch("src.worker._build_arg_parser")
    def test_listen_command(self, mock_parser_fn, mock_run_listen):
        """Listen command dispatches to _run_listen."""
        mock_parser = MagicMock()
        mock_parser_fn.return_value = mock_parser
        mock_args = argparse.Namespace(command="listen")
        mock_parser.parse_args.return_value = mock_args

        result = main()
        assert result == 0
        mock_run_listen.assert_called_once()

    @patch("src.worker._build_arg_parser")
    def test_unknown_command(self, mock_parser_fn):
        """Unknown command prints help and returns 1."""
        mock_parser = MagicMock()
        mock_parser_fn.return_value = mock_parser
        mock_args = argparse.Namespace(command="unknown")
        mock_parser.parse_args.return_value = mock_args

        result = main()
        assert result == 1
        mock_parser.print_help.assert_called_once()
