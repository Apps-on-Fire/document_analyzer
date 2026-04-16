"""Tests for the FastAPI application setup in main.py."""

from src.main import app


class TestAppSetup:
    """Tests for FastAPI app configuration."""

    def test_app_title(self):
        """App title is set correctly."""
        assert app.title == "NextLex Legal QA API"

    def test_app_version(self):
        """App version is set correctly."""
        assert app.version == "0.1.0"

    def test_includes_health_router(self):
        """Health router is registered (has /health route)."""
        route_paths = [route.path for route in app.routes]
        assert "/health" in route_paths

    def test_includes_query_router(self):
        """Query router is registered (has /api/v1/query route)."""
        route_paths = [route.path for route in app.routes]
        assert "/api/v1/query" in route_paths

    def test_includes_feedback_route(self):
        """Feedback route is registered."""
        route_paths = [route.path for route in app.routes]
        assert "/api/v1/feedback" in route_paths

    def test_includes_query_get_route(self):
        """GET query/{query_id} route is registered."""
        route_paths = [route.path for route in app.routes]
        assert "/api/v1/query/{query_id}" in route_paths

    def test_cors_middleware_configured(self):
        """CORS middleware is present in the middleware stack."""
        # FastAPI stores user_middleware as Middleware objects
        middleware_cls_names = [mw.cls.__name__ for mw in app.user_middleware]
        assert "CORSMiddleware" in middleware_cls_names
