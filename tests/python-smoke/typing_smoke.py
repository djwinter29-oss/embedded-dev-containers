import requests
import yaml
from flask import Flask


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/status")
    def status() -> str:
        return yaml.safe_dump({"status": "ok"})

    return app


def create_request(url: str) -> requests.PreparedRequest:
    return requests.Request("GET", url).prepare()
