import os
import secrets
from pathlib import Path

import click
from flask import Flask, abort, redirect, send_from_directory, url_for

from .coordinator import coordinator
from .demo import initialize_demo, polish_samples
from .forms import csrf_token
from .planning_routes import planning
from .presentation import (
    SHIFT_DETAILS,
    clock12,
    exact_utc,
    relative_time,
    schedule_order,
)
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
    app.register_blueprint(planning)
    app.jinja_env.globals.update(
        csrf_token=csrf_token, status_labels=STATUS_LABELS, shift_details=SHIFT_DETAILS
    )
    app.jinja_env.filters.update(
        relative_time=relative_time,
        exact_utc=exact_utc,
        schedule_order=schedule_order,
        clock12=clock12,
    )

    @app.get("/calendar-assets/<path:name>")
    def calendar_asset(name):
        if name not in {
            "calendar.mjs",
            "calendar.css",
            "workspace.css",
            "fonts/InterVariable.woff2",
            "flask-planning.mjs",
        }:
            abort(404)
        return send_from_directory(Path(app.root_path).parent / "docs", name)

    @app.get("/")
    def index():
        return redirect(url_for("coordinator.dashboard"))

    @app.cli.command("init-demo")
    def init_demo():
        """Create the synthetic local demo once."""
        initialized = initialize_demo(app.extensions["coordinator_store"])
        click.echo("Demo ready." if initialized else "Existing demo preserved.")

    @app.cli.command("polish-samples")
    def polish_demo_samples():
        """Update legacy sample names and add a declined sample without resetting decisions."""
        polish_samples(app.extensions["coordinator_store"])
        click.echo("Sample names refreshed; existing decisions preserved.")

    return app
