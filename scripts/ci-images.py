#!/usr/bin/env python3
"""Image metadata and path selection shared by validation and release workflows."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {
    "zephyr-dev": "-zephyr{ZEPHYR_VERSION}-sdk{ZEPHYR_SDK_VERSION}",
    "pico-dev": "-sdk{PICO_SDK_VERSION}-arm{ARM_GNU_VERSION}",
    "stm32-dev": "-arm{ARM_GNU_VERSION}-rust{RUST_VERSION}",
    "esp-idf-dev": "-idf{IDF_VERSION}-rust{RUST_VERSION}",
    "embedded-c-dev": "-gcc{GCC_MAJOR}-ceedling{CEEDLING_VERSION}",
    "embedded-rust-dev": "-rust{RUST_VERSION}",
}
SHARED_PATHS = (
    ".dockerignore",
    ".github/actions/build-image/",
    ".github/workflows/validate.yml",
    ".github/workflows/publish.yml",
    ".github/workflows/publish-dev.yml",
    "scripts/ci-images.py",
)


def version_for(name, root=ROOT):
    directory = root / "images" / name
    version = (directory / "version").read_text().strip()
    arguments = dict(
        re.findall(r"^ARG ([A-Z_]+)=(.+)$", (directory / "Dockerfile").read_text(), re.M)
    )
    suffix = SUFFIXES[name].format(**arguments)
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+" + re.escape(suffix), version):
        raise ValueError(f"{name}: version must be environment SemVer followed by {suffix}")
    return version


def affected_images(paths):
    paths = [path for path in paths if not path.endswith(".md")]
    if any(
        path == shared or (shared.endswith("/") and path.startswith(shared))
        for path in paths
        for shared in SHARED_PATHS
    ):
        return list(SUFFIXES)
    return [
        name
        for name in SUFFIXES
        if any(
            path.startswith((f"images/{name}/", f"tests/{name.removesuffix('-dev')}-smoke/"))
            or path == f"scripts/validate-{name.removesuffix('-dev')}.sh"
            for path in paths
        )
    ]


def release_changed(image, tag):
    previous = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0", "--match", f"{image}/v*", f"{tag}^"],
        cwd=ROOT, text=True, capture_output=True,
    )
    if previous.returncode != 0:
        return True
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", "-z", previous.stdout.strip(), tag], cwd=ROOT, text=True
    )
    paths = [path for path in changed.split("\0") if path and path != f"images/{image}/version"]
    return image in affected_images(paths)


def matrix_for(names):
    return {
        "include": [
            {"image": name, "architecture": arch, "runner": runner}
            for name in names
            for arch, runner in (("amd64", "ubuntu-24.04"), ("arm64", "ubuntu-24.04-arm"))
        ]
    }


def write_outputs(values):
    text = "".join(f"{key}={value}\n" for key, value in values.items())
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(text)
    else:
        print(text, end="")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    metadata = commands.add_parser("metadata")
    metadata.add_argument("image", choices=SUFFIXES)
    release = commands.add_parser("release-changed")
    release.add_argument("image", choices=SUFFIXES)
    release.add_argument("tag")
    commands.add_parser("matrix")
    args = parser.parse_args()
    if args.command == "metadata":
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        write_outputs({
            "version": version_for(args.image),
            "semver": version_for(args.image).split("-", 1)[0],
            "dev_tag": f"dev-{revision[:12]}",
            "image": f"ghcr.io/{os.environ['GITHUB_REPOSITORY_OWNER'].lower()}/{args.image}",
            "revision": revision,
            "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "script": f"validate-{args.image.removesuffix('-dev')}.sh",
        })
        return

    if args.command == "release-changed":
        write_outputs({"changed": str(release_changed(args.image, args.tag)).lower()})
        return

    event_name = os.environ["GITHUB_EVENT_NAME"]
    if event_name in ("workflow_dispatch", "schedule"):
        names = list(SUFFIXES)
    else:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
        if event_name == "pull_request":
            before, after = event["pull_request"]["base"]["sha"], event["pull_request"]["head"]["sha"]
        elif event_name == "push":
            before, after = event["before"], event["after"]
        else:
            raise ValueError(f"Unsupported event: {event_name}")
        if before == "0" * 40:
            names = list(SUFFIXES)
        else:
            changed = subprocess.check_output(
                ["git", "diff", "--name-only", "-z", before, after], cwd=ROOT, text=True
            )
            names = affected_images([path for path in changed.split("\0") if path])
    write_outputs({
        "matrix": json.dumps(matrix_for(names), separators=(",", ":")),
        "images": json.dumps(names),
        "has_changes": str(bool(names)).lower(),
    })


if __name__ == "__main__":
    main()
