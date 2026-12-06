import pytest

from harbor_helpers import create_app


@pytest.fixture
def app(tmp_path):
    app = create_app({"DATABASE": tmp_path / "test.sqlite3", "TESTING": True})
    result = app.test_cli_runner().invoke(args=["init-demo"])
    assert result.exit_code == 0, result.output
    return app


@pytest.fixture
def store(app):
    return app.extensions["coordinator_store"]
