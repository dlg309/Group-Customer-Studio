import os
import secrets
from pathlib import Path

import click
from flask import Flask, redirect, url_for

from .coordinator import coordinator
from .demo import initialize_demo
from .forms import csrf_token
from .store import STATUS_LABELS, CoordinatorStore
from .volunteer import volunteer


def create_app(config=None, *, store=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=Path(app.instance_path) / "harbor-demo.sqlite3",
        SECRET_KEY=secrets.token_hex(32),
        TRUSTED_HOSTS=["localhost", "127.0.0.1"],
    )
    app.config.update(config or {})
    os.makedirs(app.instance_path, exist_ok=True)
    app.extensions["coordinator_store"] = store or CoordinatorStore(
        app.config["DATABASE"]
    )
    app.register_blueprint(coordinator)
    app.register_blueprint(volunteer)
    app.jinja_env.globals.update(csrf_token=csrf_token, status_labels=STATUS_LABELS)

    @app.get("/")
    def index():
        return redirect(url_for("coordinator.dashboard"))

    @app.cli.command("init-demo")
    def init_demo():
        """Create the synthetic local demo once."""
        initialized = initialize_demo(app.extensions["coordinator_store"])
        click.echo("Demo ready." if initialized else "Existing demo preserved.")

    return app
