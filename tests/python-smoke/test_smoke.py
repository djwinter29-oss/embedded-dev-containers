import shutil
import subprocess
import sys
from pathlib import Path
from threading import Thread
from zipfile import ZipFile

import hid
import requests
import serial
import yaml
from playwright.sync_api import sync_playwright
from typing_smoke import create_app, create_request
from werkzeug.serving import make_server


def test_pyserial_loopback_url() -> None:
    with serial.serial_for_url("loop://", timeout=1) as port:
        port.write(b"ping")
        assert port.read(4) == b"ping"


def test_http_dashboard_and_yaml() -> None:
    with make_server("127.0.0.1", 0, create_app()) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            with requests.Session() as session:
                response = session.send(
                    create_request(f"http://127.0.0.1:{server.server_port}/status"),
                    timeout=5,
                )
                response.raise_for_status()
                assert yaml.safe_load(response.text) == {"status": "ok"}
        finally:
            server.shutdown()
            thread.join()


def test_hid_bindings() -> None:
    assert isinstance(hid.enumerate(), list)


def test_headless_chromium() -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.set_content("<h1>Container tooling</h1>")
            assert page.locator("h1").inner_text() == "Container tooling"
        finally:
            browser.close()


def test_editable_build_backend(tmp_path: Path) -> None:
    project = tmp_path / "package"
    shutil.copytree(Path(__file__).parent / "package", project)
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from hatchling.build import build_editable; build_editable('dist')",
        ],
        cwd=project,
        check=True,
    )
    (wheel,) = project.glob("dist/*.whl")
    with ZipFile(wheel) as archive:
        assert any(name.endswith(".pth") for name in archive.namelist())
